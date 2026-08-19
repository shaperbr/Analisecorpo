"""Interface de linha de comando do Analisecorpo.

    python -m analisecorpo demo --saida examples/saida
    python -m analisecorpo analisar foto.jpg --usuario ana --data 2026-08-01 --salvar
    python -m analisecorpo comparar --usuario ana
    python -m analisecorpo relatorio --usuario ana --saida relatorios/
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from analisecorpo import __version__
from analisecorpo.compare import compare, trend
from analisecorpo.models import Session
from analisecorpo.pipeline import analyze_photo
from analisecorpo.report import render_overlay, to_markdown
from analisecorpo.segmentation import get_segmenter, load_image
from analisecorpo.storage import SessionStore


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"data inválida: {value!r} (use AAAA-MM-DD)") from exc


def _mask_of(session: Session, segmenter: str):
    """Recalcula a máscara de uma sessão salva, para desenhar a sobreposição."""
    if not session.image_path or not Path(session.image_path).exists():
        raise FileNotFoundError(
            f"foto original da sessão {session.session_id} não está mais disponível"
        )
    image = load_image(session.image_path)
    return get_segmenter(segmenter).mask(image)


def _print_session(session: Session) -> None:
    print(f"sessão {session.session_id}  ({session.captured_at.isoformat()})")
    recusada = "" if session.quality.usable else "  [RECUSADA]"
    print(f"  qualidade: {session.quality.score:.0%}{recusada}")
    for issue in session.quality.issues:
        print(f"    - {issue}")
    print("  medidas (proporção da estatura):")
    for name, value in session.metrics.comparable().items():
        print(f"    {name:>18}: {value:.4f}")


def _print_comparison(comparison) -> None:
    print(f"\n{comparison.summary}")
    print(f"confiança: {comparison.confidence:.0%}")
    for name, change in comparison.changes.items():
        mark = "*" if change.significant else " "
        print(
            f"  {mark} {name:>18}: {change.before:.4f} -> {change.after:.4f}"
            f"  ({change.percent:+.1%})"
        )
    for warning in comparison.warnings:
        print(f"  ! {warning}")


def cmd_analisar(args: argparse.Namespace) -> int:
    session = analyze_photo(
        args.imagem,
        user_id=args.usuario,
        captured_at=args.data,
        segmenter=args.segmentador,
        pose_backend=args.pose,
    )
    _print_session(session)
    if args.salvar:
        path = SessionStore(args.dados).save(session)
        print(f"\nsalvo em {path}")
    if args.json:
        print(json.dumps(session.to_dict(), indent=2, ensure_ascii=False))
    return 0


def cmd_comparar(args: argparse.Namespace) -> int:
    store = SessionStore(args.dados)
    sessions = store.list(args.usuario)

    if args.de and args.para:
        selected = [store.get(args.usuario, args.de), store.get(args.usuario, args.para)]
        if not all(selected):
            print("sessão não encontrada para o usuário informado", file=sys.stderr)
            return 1
        before, after = selected
    else:
        if len(sessions) < 2:
            print("são necessárias ao menos 2 sessões salvas", file=sys.stderr)
            return 1
        before, after = sessions[0], sessions[-1]

    comparison = compare(
        before.metrics,
        after.metrics,
        before.quality,
        after.quality,
        before.captured_at,
        after.captured_at,
    )
    print(f"comparando {before.session_id} -> {after.session_id}")
    _print_comparison(comparison)
    return 0


def cmd_evolucao(args: argparse.Namespace) -> int:
    sessions = SessionStore(args.dados).list(args.usuario)
    if len(sessions) < 3:
        print("tendência exige ao menos 3 sessões salvas", file=sys.stderr)
        return 1

    slope = trend([(s.captured_at, s.metrics) for s in sessions], metric=args.metrica)
    print(f"{args.metrica}: {slope:+.6f} por dia  ({slope * 30:+.4f} por mês)")
    for session in sessions:
        value = session.metrics.comparable()[args.metrica]
        print(f"  {session.captured_at.isoformat()}  {value:.4f}")
    return 0


def cmd_relatorio(args: argparse.Namespace) -> int:
    store = SessionStore(args.dados)
    sessions = store.list(args.usuario)
    if len(sessions) < 2:
        print("são necessárias ao menos 2 sessões salvas", file=sys.stderr)
        return 1

    before, after = sessions[0], sessions[-1]
    comparison = compare(
        before.metrics,
        after.metrics,
        before.quality,
        after.quality,
        before.captured_at,
        after.captured_at,
    )

    output = Path(args.saida)
    output.mkdir(parents=True, exist_ok=True)
    markdown = output / f"{args.usuario}-evolucao.md"
    markdown.write_text(to_markdown(comparison, before, after), encoding="utf-8")
    print(f"relatório: {markdown}")

    try:
        overlay = render_overlay(
            _mask_of(before, args.segmentador),
            _mask_of(after, args.segmentador),
            output / f"{args.usuario}-sobreposicao.png",
        )
        print(f"sobreposição: {overlay}")
    except FileNotFoundError as exc:
        print(f"sem sobreposição: {exc}")
    return 0


def cmd_apagar(args: argparse.Namespace) -> int:
    removed = SessionStore(args.dados).delete_user(args.usuario)
    print("dados apagados" if removed else "nada encontrado para esse usuário")
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    """Roda o pipeline ponta a ponta em silhuetas sintéticas, sem foto real."""
    from analisecorpo.synthetic import recomposition_series, save

    output = Path(args.saida)
    fotos = output / "fotos"
    store = SessionStore(output / "sessions")
    origin = date(2026, 1, 6)

    for day, shape in recomposition_series():
        captured = date.fromordinal(origin.toordinal() + day)
        path = save(shape, fotos / f"demo-{captured.isoformat()}.png")
        session = analyze_photo(
            path,
            user_id="demo",
            captured_at=captured,
            segmenter="threshold",
            pose_backend="heuristic",
        )
        store.save(session)
        print(f"{captured.isoformat()}  cintura={session.metrics.waist_ratio:.4f}  "
              f"ombro={session.metrics.shoulder_ratio:.4f}  qualidade={session.quality.score:.0%}")

    shared = argparse.Namespace(
        usuario="demo",
        dados=output / "sessions",
        saida=output,
        segmentador="threshold",
        metrica="waist_ratio",
        de=None,
        para=None,
    )
    cmd_comparar(shared)
    print()
    cmd_evolucao(shared)
    print()
    cmd_relatorio(shared)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="analisecorpo",
        description="Análise de evolução corporal por visão computacional.",
    )
    parser.add_argument("--version", action="version", version=f"analisecorpo {__version__}")
    sub = parser.add_subparsers(dest="comando", required=True)

    def add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--dados", default="data/sessions", help="diretório das sessões salvas")

    p = sub.add_parser("analisar", help="processa uma foto")
    p.add_argument("imagem")
    p.add_argument("--usuario", required=True)
    p.add_argument("--data", type=_parse_date, default=date.today())
    p.add_argument("--segmentador", default="auto", choices=["auto", "threshold", "mediapipe"])
    p.add_argument("--pose", default="auto", choices=["auto", "heuristic", "mediapipe"])
    p.add_argument("--salvar", action="store_true")
    p.add_argument("--json", action="store_true")
    add_common(p)
    p.set_defaults(func=cmd_analisar)

    p = sub.add_parser("comparar", help="compara duas sessões salvas")
    p.add_argument("--usuario", required=True)
    p.add_argument("--de")
    p.add_argument("--para")
    add_common(p)
    p.set_defaults(func=cmd_comparar)

    p = sub.add_parser("evolucao", help="tendência de uma métrica no tempo")
    p.add_argument("--usuario", required=True)
    p.add_argument("--metrica", default="waist_ratio")
    add_common(p)
    p.set_defaults(func=cmd_evolucao)

    p = sub.add_parser("relatorio", help="gera relatório markdown + sobreposição")
    p.add_argument("--usuario", required=True)
    p.add_argument("--saida", default="relatorios")
    p.add_argument("--segmentador", default="auto", choices=["auto", "threshold", "mediapipe"])
    add_common(p)
    p.set_defaults(func=cmd_relatorio)

    p = sub.add_parser("apagar", help="apaga todos os dados de um usuário (LGPD)")
    p.add_argument("--usuario", required=True)
    add_common(p)
    p.set_defaults(func=cmd_apagar)

    p = sub.add_parser("demo", help="roda o pipeline em silhuetas sintéticas")
    p.add_argument("--saida", default="examples/saida")
    p.set_defaults(func=cmd_demo)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError) as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

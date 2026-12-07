"""Descarga los pesos del modelo desde Hugging Face.

Uso (desde la carpeta ``backend``):

    python scripts/download_model.py
    python scripts/download_model.py --force

El archivo se guarda en ``backend/models/best.pt``. Si la descarga falla,
el script muestra las instrucciones para hacerlo manualmente.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = BACKEND_DIR / "models" / "best.pt"
DEFAULT_REPO = "killuminati1/construction-ppe-yolov8"
DEFAULT_FILENAME = "best.pt"
MIN_VALID_BYTES = 1_000_000  # los pesos reales pesan ~28 MB


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Descarga los pesos del modelo de EPP")
    parser.add_argument("--repo-id", default=DEFAULT_REPO, help="Repositorio de Hugging Face")
    parser.add_argument("--filename", default=DEFAULT_FILENAME, help="Archivo de pesos en el repo")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Ruta destino")
    parser.add_argument("--force", action="store_true", help="Sobrescribe si ya existe")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output: Path = args.output if args.output.is_absolute() else BACKEND_DIR / args.output
    output = output.resolve()

    if output.is_file() and output.stat().st_size >= MIN_VALID_BYTES and not args.force:
        print(f"[ok] Los pesos ya existen: {output} ({output.stat().st_size / 1e6:.1f} MB)")
        return 0

    output.parent.mkdir(parents=True, exist_ok=True)

    try:
        from huggingface_hub import hf_hub_download
    except ImportError:
        print("[error] Falta huggingface_hub. Instala: pip install huggingface_hub", file=sys.stderr)
        return 1

    print(f"[..] Descargando {args.repo_id}/{args.filename} ...")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            downloaded = Path(
                hf_hub_download(
                    repo_id=args.repo_id,
                    filename=args.filename,
                    local_dir=tmp,
                )
            )
            shutil.copy2(downloaded, output)
    except Exception as exc:  # noqa: BLE001 - se muestra un mensaje accionable
        print(f"[error] No se pudo descargar el modelo: {exc}", file=sys.stderr)
        print(
            "\nDescarga manual:\n"
            f"  1. Abre https://huggingface.co/{args.repo_id}/blob/main/{args.filename}\n"
            "  2. Descarga el archivo con el botón de descarga.\n"
            f"  3. Guárdalo como: {output}\n"
            "  4. Comprueba que pese más de 1 MB y vuelve a arrancar el backend.\n",
            file=sys.stderr,
        )
        return 1

    size = output.stat().st_size
    if size < MIN_VALID_BYTES:
        print(f"[error] El archivo descargado es demasiado pequeño ({size} bytes).", file=sys.stderr)
        return 1

    print(f"[ok] Pesos guardados en {output} ({size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

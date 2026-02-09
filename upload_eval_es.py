"""
Script para subir archivos de audio y crear una evaluación humana
usando el SDK de Podonos.

Requisitos:
  - Variable de entorno PODONOS_API_KEY configurada.
  - Un archivo JSON de mapeo con el formato:
      {
        "archivo1.wav": "Transcripción del archivo 1",
        "archivo2.wav": "Transcripción del archivo 2"
      }
  - Archivos de audio en formato WAV.

Uso:
  python upload_eval_es.py --mapping mapping.json

  Opciones:
    --mapping   Ruta al archivo JSON de mapeo filename → transcripción (requerido)
    --audio-dir Directorio de los archivos WAV (default: /mnt/persistent2/zihan/code/rsb_prod1216/Resembletron)
    --name      Nombre de la evaluación (default: auto-generado)
    --desc      Descripción de la evaluación (opcional)
"""

import argparse
import json
import os
import sys
from pathlib import Path

import podonos
from podonos import File

# ---------- Configuración por defecto ----------
DEFAULT_AUDIO_DIR = "/mnt/persistent2/zihan/code/rsb_prod1216/Resembletron"
MODEL_TAG = "mtl_es0209"
NUM_EVAL = 5
LANGUAGE = "es-es"
TEMPLATE_JSON_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eval_template_es.json")


def load_mapping(mapping_path: str) -> dict:
    """Carga el archivo JSON de mapeo filename → transcripción."""
    path = Path(mapping_path)
    if not path.exists():
        print(f"ERROR: No se encontró el archivo de mapeo: {mapping_path}")
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        mapping = json.load(f)
    if not isinstance(mapping, dict) or len(mapping) == 0:
        print("ERROR: El archivo de mapeo debe ser un JSON con al menos una entrada {filename: script}.")
        sys.exit(1)
    return mapping


def load_template(template_path: str) -> dict:
    """Carga el template JSON de evaluación."""
    path = Path(template_path)
    if not path.exists():
        print(f"ERROR: No se encontró el template de evaluación: {template_path}")
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser(
        description="Subir audios a Podonos para evaluación de español de España."
    )
    parser.add_argument(
        "--mapping",
        required=True,
        help="Ruta al archivo JSON de mapeo: {filename.wav: transcripción}",
    )
    parser.add_argument(
        "--audio-dir",
        default=DEFAULT_AUDIO_DIR,
        help=f"Directorio con los archivos WAV (default: {DEFAULT_AUDIO_DIR})",
    )
    parser.add_argument(
        "--name",
        default=None,
        help="Nombre de la evaluación (default: auto-generado)",
    )
    parser.add_argument(
        "--desc",
        default=None,
        help="Descripción de la evaluación (opcional)",
    )
    parser.add_argument(
        "--template",
        default=TEMPLATE_JSON_PATH,
        help=f"Ruta al template JSON (default: {TEMPLATE_JSON_PATH})",
    )
    args = parser.parse_args()

    # --- Verificar API key ---
    api_key = os.environ.get("PODONOS_API_KEY")
    if not api_key:
        print("ERROR: La variable de entorno PODONOS_API_KEY no está configurada.")
        print("  export PODONOS_API_KEY='tu-api-key'")
        sys.exit(1)

    # --- Cargar archivos de configuración ---
    mapping = load_mapping(args.mapping)
    template = load_template(args.template)

    audio_dir = Path(args.audio_dir)
    if not audio_dir.is_dir():
        print(f"ERROR: El directorio de audio no existe: {audio_dir}")
        sys.exit(1)

    # --- Validar que los archivos WAV existen ---
    missing = []
    for filename in mapping:
        filepath = audio_dir / filename
        if not filepath.exists():
            missing.append(str(filepath))
    if missing:
        print(f"ERROR: {len(missing)} archivo(s) de audio no encontrado(s):")
        for m in missing[:10]:
            print(f"  - {m}")
        if len(missing) > 10:
            print(f"  ... y {len(missing) - 10} más.")
        sys.exit(1)

    print(f"Archivos de audio encontrados: {len(mapping)}")
    print(f"Directorio de audio: {audio_dir}")
    print(f"Model tag: {MODEL_TAG}")
    print(f"Idioma: {LANGUAGE}")
    print(f"Evaluadores por archivo: {NUM_EVAL}")
    print(f"Auto-start: No (revisión manual)")
    print(f"Anotación: Sí")
    print(f"Normalización de sonoridad: Sí")
    print()

    # --- Inicializar cliente ---
    client = podonos.init(api_key=api_key)

    # --- Crear evaluador con template JSON personalizado ---
    etor = client.create_evaluator_from_template_json(
        json=template,
        name=args.name,
        custom_type="SINGLE",
        desc=args.desc,
        lan=LANGUAGE,
        num_eval=NUM_EVAL,
        use_annotation=True,
        use_loudness_normalization=True,
        auto_start=False,
    )

    eval_id = etor.get_evaluation_id()
    print(f"Evaluación creada. ID: {eval_id}")
    print(f"Subiendo {len(mapping)} archivo(s)...")

    # --- Subir archivos ---
    uploaded = 0
    for filename, script_text in mapping.items():
        filepath = audio_dir / filename
        etor.add_file(
            File(
                path=str(filepath),
                model_tag=MODEL_TAG,
                script=script_text,
            )
        )
        uploaded += 1
        if uploaded % 50 == 0:
            print(f"  Subidos: {uploaded}/{len(mapping)}")

    print(f"  Subidos: {uploaded}/{len(mapping)} (completado)")

    # --- Finalizar ---
    result = etor.close()
    print()
    print("=" * 60)
    print("Evaluación finalizada exitosamente.")
    print(f"  ID de evaluación: {eval_id}")
    print(f"  Archivos subidos: {uploaded}")
    print(f"  Estado: Pendiente de revisión manual")
    print("  Inicie la evaluación desde el workspace de Podonos.")
    print("=" * 60)


if __name__ == "__main__":
    main()

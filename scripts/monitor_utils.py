import os
import sys
import json
import argparse
import time
import fcntl
import re  # <--- NUEVO: Necesario para buscar y reemplazar
from datetime import datetime

def update_live_dashboard(data):
    html_path = os.environ.get("LIVE_DASHBOARD_PATH")

    if not html_path or not os.path.exists(html_path):
        return

    # Definir estilos según estado
    status_lower = data["status"].lower()
    if status_lower == "success": 
        css_class = "st-success"
        icon = "✅"
    elif status_lower == "failed": 
        css_class = "st-failed"
        icon = "❌"
    else: # running u otros
        css_class = "st-running"
        icon = "⏳"

    # ID ÚNICO para la fila (Cápsula + Job)
    # Importante: Usamos esto para encontrar la fila si ya existe
    row_id = f"row-{data['capsule']}-{data['job_name']}".replace(" ", "_").replace("/", "_")

    # El HTML de la fila
    row_html = f"""
    <tr class="job-row" id="{row_id}">
        <td><b>{data['capsule']}</b></td>
        <td>{data['job_name']}</td>
        <td>{data['stage']}</td>
        <td><span class="status-badge {css_class}">{icon} {data['status'].upper()}</span></td>
        <td>{datetime.now().strftime('%H:%M:%S')}</td>
        <td><a href="{data['job_url']}" target="_blank" class="log-link">Ver Log</a></td>
    </tr>"""

    try:
        with open(html_path, "r+", encoding='utf-8') as f:
            fcntl.flock(f, fcntl.LOCK_EX) # Bloqueo
            content = f.read()
            marker = "$$$$$$"
            
            # 1. CASO ACTUALIZACIÓN: ¿Ya existe este ID en el HTML?
            if f'id="{row_id}"' in content:
                # Usamos Regex para buscar la fila entera <tr>...</tr> que tenga ese ID y reemplazarla
                # Explicación regex: <tr[^>]*id="row_id"[^>]*>.*?</tr>
                pattern = re.compile(f'<tr[^>]*id="{row_id}"[^>]*>.*?</tr>', re.DOTALL)
                new_content = pattern.sub(row_html.strip(), content)
                
                f.seek(0)
                f.write(new_content)
                f.truncate()
                print(f"🔄 [DASHBOARD] Actualizado estado a {data['status'].upper()} para {data['job_name']}")
            
            # 2. CASO INSERCIÓN: No existe, lo metemos donde el marcador
            elif marker in content:
                new_content = content.replace(marker, f"{row_html}\n{marker}")
                f.seek(0)
                f.write(new_content)
                f.truncate()
                print(f"🆕 [DASHBOARD] Nuevo job registrado: {data['job_name']} ({data['status']})")
            
            else:
                print(f"⚠️ [DASHBOARD] No se encontró marcador ni fila existente.")

            fcntl.flock(f, fcntl.LOCK_UN) # Desbloqueo

    except Exception as e:
        print(f"⚠️ [DASHBOARD] Error: {e}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--capsule", required=True)
    parser.add_argument("--stage", required=True)
    parser.add_argument("--status", required=True)
    args = parser.parse_args()

    # (El resto de tu main sigue igual...)
    shared_path = os.environ.get("SHARED_BUILD_PATH", os.getcwd())
    job_real_name = os.environ.get("CI_JOB_NAME", "unknown")
    raw_name = os.path.basename(args.capsule.rstrip('/'))
    
    # NORMALIZAMOS: Si empieza por 'extracted_', se lo quitamos.
    # Así el ID siempre será 'dev_...' independientemente de la carpeta
    if raw_name.startswith("extracted_"):
        capsule_name = raw_name.replace("extracted_", "", 1)
    else:
        capsule_name = raw_name

    data = {
        "capsule": capsule_name,
        "stage": args.stage,
        "job_name": job_real_name,
        "status": args.status,
        "timestamp": datetime.now().isoformat(),
        "job_id": os.environ.get("CI_JOB_ID", "local"),
        "job_url": os.environ.get("CI_JOB_URL", "#"),
        "runner": os.environ.get("CI_RUNNER_DESCRIPTION", "unknown")
    }
    
    # (Guardado JSON opcional...)
    update_live_dashboard(data)

if __name__ == "__main__":
    main()
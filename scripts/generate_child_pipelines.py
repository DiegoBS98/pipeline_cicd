import os
import sys
import yaml
import glob

def get_capsules_from_line(line):
    """
    Retorna una lista de rutas de cápsulas basada en la línea de entrada.
    Lógica:
    - Si termina en '/' -> Es un contenedor, buscar subcarpetas.
    - Si no -> Es una cápsula única.
    """
    path = line.strip()
    capsules_found = []

    if not os.path.exists(path):
        print(f"⚠️  ADVERTENCIA: La ruta no existe, ignorando: {path}")
        return []

    # LÓGICA DE LA BARRA AL FINAL
    if path.endswith('/'):
        print(f"📂 Contenedor detectado (termina en /): {path}")
        # Buscamos subcarpetas inmediatas que parezcan cápsulas (ignorar extracted_ si existieran)
        try:
            with os.scandir(path) as entries:
                for entry in entries:
                    # Filtramos: debe ser directorio y no ser una carpeta de extracción o oculta
                    if entry.is_dir() and not entry.name.startswith('.') and not entry.name.startswith('extracted_'):
                        capsules_found.append(entry.path)
        except Exception as e:
            print(f"❌ Error leyendo directorio {path}: {e}")
    else:
        # Es una cápsula directa
        capsules_found.append(path)

    return capsules_found

def generate_child_config():
    capsules_file = os.environ.get('CAPSULES_FILE_PATH')
    architecture = os.environ.get('ARCHITECTURE', 'MH')
    
    if not capsules_file or not os.path.exists(capsules_file):
        print(f"ERROR: No se encuentra el archivo de cápsulas: {capsules_file}")
        sys.exit(1)

    print(f"--> Generando pipelines para {architecture}")
    print(f"--> Leyendo lista maestra: {capsules_file}")
    
    # 1. Expandir la lista de cápsulas
    final_sequence_list = []
    with open(capsules_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                # Aquí ocurre la magia de expansión
                found = get_capsules_from_line(line)
                final_sequence_list.extend(found)

    # Eliminar duplicados y ordenar
    final_sequence_list = sorted(list(set(final_sequence_list)))
    print(f"✅ Se procesarán {len(final_sequence_list)} cápsulas individuales en paralelo.")

    # 2. Estructura YAML
    generated_config = {
        "stages": ["triggers"],
        "variables": {
             "ARCHITECTURE": architecture,
             "SCOPE": os.environ.get("SCOPE", "ALL"),
             "DEBUG": os.environ.get("DEBUG", "false"),
             "USE_STABLE": os.environ.get("USE_STABLE", "true"),
             "CAMERA": os.environ.get("CAMERA", "camera_fc"),
             "SAVE_SPACE": os.environ.get("SAVE_SPACE", "false"),
             # Pasamos configs críticas
             "DYNAMICS_3D_DET_CONFIG": os.environ.get("DYNAMICS_3D_DET_CONFIG", ""),
             "DYNAMICS_3D_DET_CHECKPOINT": os.environ.get("DYNAMICS_3D_DET_CHECKPOINT", "")
        }
    }

    # 3. Generar Jobs
    for i, seq_path in enumerate(final_sequence_list):
        # Limpieza extra por seguridad para el nombre del job
        safe_name = os.path.basename(seq_path.rstrip('/'))
        job_name = f"cap_{i:03d}_{safe_name}"
        
        # Asignar slot de recursos (opcional, ayuda visual)
        slot_id = i % 50 
        
        generated_config[job_name] = {
            "stage": "triggers",
            "trigger": {
                "include": ".gitlab-ci-child.yml",
                "strategy": "depend"
            },
            # Pasamos la ruta EXACTA de la cápsula al hijo
            "variables": {
                "SEQUENCE_PATH": seq_path
            }
        }

    # 4. Guardar
    with open(".gitlab-ci-dynamic.yml", 'w') as f:
        yaml.dump(generated_config, f, default_flow_style=False, sort_keys=False)

if __name__ == "__main__":
    generate_child_config()
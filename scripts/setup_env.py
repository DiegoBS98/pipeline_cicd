import os
import sys
import yaml
import subprocess

def run_cmd(cmd, cwd=None):
    """Ejecuta un comando de shell y falla si hay error."""
    print(f"Exec: {cmd}")
    subprocess.check_call(cmd, shell=True, cwd=cwd)

def main():
    # 1. Obtenemos las variables clave cargadas por GitLab
    # (Ya se habrán cargado desde el config.env en el paso anterior del pipeline)
    architecture = os.environ.get("ARCHITECTURE", "").lower() # "mh" o "sdv"
    use_stable = os.environ.get("USE_STABLE", "true") == "true"
    base_path = os.getcwd() # Estamos en SHARED_BUILD_PATH
    
    if not architecture:
        print("ERROR: La variable ARCHITECTURE no está definida.")
        sys.exit(1)

    print(f"--> [SETUP] Configurando entorno para arquitectura: {architecture.upper()}")
    
    # 2. Buscamos el perfil YAML
    profile_path = os.path.join(base_path, "profiles", f"{architecture}.yaml")
    
    if not os.path.exists(profile_path):
        print(f"AVISO: No existe perfil específico {profile_path}. Usando configuración git por defecto.")
        return

    # 3. Leemos el perfil
    with open(profile_path, 'r') as f:
        config = yaml.safe_load(f)
        
    print(f"--> Perfil cargado: {config.get('description', 'Sin descripción')}")

    # 4. Ajustamos los submódulos
    # Si USE_STABLE es true, no hacemos nada (se usa el commit pegado al padre)
    # Si es false, forzamos checkout a las ramas del perfil
    if not use_stable:
        print("--> [MODE: DEVEL] Actualizando submódulos a las ramas últimas...")
        submodules_config = config.get("submodules", {})
        
        for module_name, module_data in submodules_config.items():
            branch = module_data.get("branch", "master")
            module_dir = os.path.join(base_path, "submodules", module_name)
            
            if os.path.exists(module_dir):
                print(f"    * Actualizando {module_name} -> rama '{branch}'")
                try:
                    # Fetch y checkout forzado
                    run_cmd("git fetch origin", cwd=module_dir)
                    run_cmd(f"git checkout {branch}", cwd=module_dir)
                    run_cmd(f"git pull origin {branch}", cwd=module_dir)
                except subprocess.CalledProcessError:
                    print(f"    ! ERROR actualizando {module_name}. Continuando...")
            else:
                print(f"    ! ERROR: El directorio {module_dir} no existe.")
    else:
        print("--> [MODE: STABLE] Usando commits fijos del repositorio padre.")

if __name__ == "__main__":
    main()
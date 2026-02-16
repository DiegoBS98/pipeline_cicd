import os
import sys
import argparse
import subprocess

def main():
    parser = argparse.ArgumentParser(description="Wrapper inteligente para saltar ejecuciones si el output existe.")
    
    # Argumentos
    parser.add_argument("--check", required=True, help="Ruta del archivo o carpeta que debería generar este comando.")
    parser.add_argument("--cmd", required=True, help="El comando real a ejecutar si el archivo no existe (entre comillas).")
    parser.add_argument("--force", action="store_true", help="Si se activa, ejecuta el comando aunque el archivo exista.")
    
    args = parser.parse_args()

    # 1. Verificación de existencia
    # Comprobamos si existe el archivo (o carpeta) y si NO nos han obligado a forzar
    if os.path.exists(args.check) and not args.force:
        # Lógica de "Golden Data" / Cache
        print(f"✅ [SMART SKIP] El objetivo '{args.check}' ya existe. Saltando ejecución.")
        sys.exit(0) # Salimos con éxito (GitLab lo verá verde)

    # 2. Ejecución real
    if args.force:
        print(f"⚠️ [FORCE] Se ha forzado la regeneración de '{args.check}'.")
    else:
        print(f"⚙️ [EXEC] El objetivo '{args.check}' no existe. Iniciando proceso...")

    try:
        # Ejecutamos el comando pasado en --cmd
        # shell=True permite comandos complejos con pipes o argumentos
        subprocess.run(args.cmd, shell=True, check=True)
        
        # 3. Verificación post-ejecución (Opcional pero recomendada)
        if not os.path.exists(args.check):
            print(f"⚠️ [WARNING] El comando terminó con éxito pero no generó '{args.check}'.")
            # Podríamos fallar aquí, pero a veces los scripts generan outputs dinámicos. 
            # Dejamos que pase, pero avisamos.

    except subprocess.CalledProcessError as e:
        print(f"❌ [ERROR] El comando falló con código de salida: {e.returncode}")
        sys.exit(e.returncode)

if __name__ == "__main__":
    main()
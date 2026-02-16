import os
import datetime
import fcntl
import sys

# --- CONFIGURACIÓN ---
DASHBOARD_DIR = "/data7/ci_cd/dashboard"
MARKER = "$$$$$$"

# 1. PLANTILLA DEL ÍNDICE (LISTA DE PIPELINES)
INDEX_TEMPLATE = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="refresh" content="60"> <title>Historial de Ejecuciones</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
        body {{ font-family: 'Inter', sans-serif; background: #f8fafc; padding: 40px; color: #334155; }}
        .container {{ max-width: 1000px; margin: 0 auto; background: white; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); padding: 30px; }}
        h1 {{ margin-top: 0; color: #0f172a; border-bottom: 2px solid #e2e8f0; padding-bottom: 20px; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
        th {{ text-align: left; padding: 15px; background: #f1f5f9; color: #475569; font-size: 0.85rem; text-transform: uppercase; font-weight: 700; border-bottom: 2px solid #e2e8f0; }}
        td {{ padding: 15px; border-bottom: 1px solid #e2e8f0; vertical-align: middle; }}
        tr:hover {{ background: #f8fafc; }}
        .btn-view {{ background: #2563eb; color: white; text-decoration: none; padding: 8px 16px; border-radius: 6px; font-weight: 600; font-size: 0.9rem; transition: 0.2s; display: inline-block; }}
        .btn-view:hover {{ background: #1d4ed8; }}
        .tag {{ display: inline-block; padding: 4px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 700; }}
        .tag-mh {{ background: #e0e7ff; color: #3730a3; }}
        .tag-sdv {{ background: #dcfce7; color: #166534; }}
        .pipeline-id {{ font-family: monospace; font-size: 1.1rem; color: #0f172a; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🗂️ Historial de Pipelines</h1>
        <table>
            <thead>
                <tr>
                    <th>ID Pipeline</th>
                    <th>Arquitectura</th>
                    <th>Scope</th>
                    <th>Fecha Inicio</th>
                    <th>Acción</th>
                </tr>
            </thead>
            <tbody>
                {MARKER}
            </tbody>
        </table>
    </div>
</body>
</html>"""

def main():
    os.makedirs(DASHBOARD_DIR, exist_ok=True)

    pipeline_id = os.environ.get("CI_PIPELINE_ID", "local")
    shared_path = os.environ.get("SHARED_BUILD_PATH", os.getcwd())
    
    architecture = os.environ.get("ARCHITECTURE", "UNKNOWN")
    scope = os.environ.get("SCOPE", "UNKNOWN")
    start_time = datetime.datetime.now().strftime('%d/%m/%Y %H:%M')
    
    dash_filename = f"dashboard_{pipeline_id}.html"
    dash_path = os.path.join(DASHBOARD_DIR, dash_filename)
    index_path = os.path.join(DASHBOARD_DIR, "index.html")

    # -----------------------------------------------------------
    # 2. GENERAR DASHBOARD INDIVIDUAL (CON BOTÓN Y PERSISTENCIA)
    # -----------------------------------------------------------
    print(f"📊 Inicializando dashboard individual: {dash_path}")
    
    html_content = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Pipeline {pipeline_id}</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{ --primary: #2563eb; --bg: #f8fafc; --text: #1e293b; --border: #e2e8f0; }}
        body {{ font-family: 'Inter', sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 20px; }}
        .header {{ background: white; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }}
        h1 {{ margin: 0; font-size: 1.5rem; color: #0f172a; }}
        .meta {{ color: #64748b; font-size: 0.9rem; margin-top: 5px; }}
        .badge {{ background: #eff6ff; color: var(--primary); padding: 4px 8px; border-radius: 6px; font-weight: 600; font-size: 0.8rem; margin-right: 5px; }}
        
        /* Botones */
        .actions {{ display: flex; gap: 10px; }}
        .btn {{ text-decoration: none; padding: 8px 16px; border-radius: 8px; font-weight: 600; transition: 0.2s; border: none; cursor: pointer; font-size: 0.9rem; font-family: 'Inter', sans-serif; }}
        .btn-back {{ background: #cbd5e1; color: #334155; }}
        .btn-back:hover {{ background: #94a3b8; color: white; }}
        .btn-refresh {{ background: #10b981; color: white; display: flex; align-items: center; gap: 5px; }}
        .btn-refresh:hover {{ background: #059669; }}
        .btn-refresh:active {{ transform: scale(0.98); }}

        .filters {{ background: white; padding: 15px; border-radius: 12px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 20px; border: 1px solid var(--border); }}
        .filter-group {{ flex: 1; min-width: 150px; }}
        .filter-group label {{ display: block; font-size: 0.75rem; font-weight: 700; color: #64748b; margin-bottom: 4px; text-transform: uppercase; }}
        .filter-input {{ width: 100%; padding: 8px 12px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 0.9rem; outline: none; box-sizing: border-box; }}
        
        .table-container {{ background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); }}
        table {{ width: 100%; border-collapse: collapse; }}
        th {{ background: #f1f5f9; text-align: left; padding: 12px 16px; font-size: 0.8rem; text-transform: uppercase; color: #475569; font-weight: 700; border-bottom: 2px solid var(--border); }}
        td {{ padding: 12px 16px; border-bottom: 1px solid var(--border); font-size: 0.9rem; }}
        
        .status-badge {{ display: inline-flex; align-items: center; padding: 4px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px; }}
        .st-success {{ background: #dcfce7; color: #166534; }}
        .st-failed {{ background: #fee2e2; color: #991b1b; }}
        .st-running {{ background: #fef9c3; color: #854d0e; }}
        .log-link {{ color: var(--primary); text-decoration: none; font-weight: 600; font-size: 0.85rem; }}
    </style>
</head>
<body>
    <div class="header">
        <div class="title">
            <h1>🚀 Monitor #{pipeline_id}</h1>
            <div class="meta">
                <span class="badge">{architecture}</span>
                <span class="badge">{scope}</span>
                <span class="badge">📅 {start_time}</span>
            </div>
        </div>
        <div class="actions">
            <button onclick="window.location.reload()" class="btn btn-refresh">🔄 Actualizar</button>
            <a href="index.html" class="btn btn-back">⬅️ Historial</a>
        </div>
    </div>

    <div class="filters">
        <div class="filter-group"><label>Cápsula</label><input type="text" id="fCapsule" class="filter-input" placeholder="Buscar..." onkeyup="applyFilters()"></div>
        <div class="filter-group"><label>Job</label><input type="text" id="fJob" class="filter-input" placeholder="Buscar..." onkeyup="applyFilters()"></div>
        <div class="filter-group"><label>Stage</label><input type="text" id="fStage" class="filter-input" placeholder="Buscar..." onkeyup="applyFilters()"></div>
        <div class="filter-group"><label>Estado</label>
            <select id="fStatus" class="filter-input" onchange="applyFilters()">
                <option value="">Todos</option>
                <option value="SUCCESS">✅ Success</option>
                <option value="FAILED">❌ Failed</option>
                <option value="RUNNING">⏳ Running</option>
            </select>
        </div>
    </div>

    <div class="table-container">
        <table id="mainTable">
            <thead><tr><th>Cápsula</th><th>Job Name</th><th>Stage</th><th>Estado</th><th>Hora</th><th>Log</th></tr></thead>
            <tbody id="tableBody">{MARKER}</tbody>
        </table>
    </div>

    <script>
        // 1. AL CARGAR: Recuperar filtros guardados y aplicarlos
        window.onload = function() {{
            if (sessionStorage.getItem('fCapsule')) document.getElementById('fCapsule').value = sessionStorage.getItem('fCapsule');
            if (sessionStorage.getItem('fJob')) document.getElementById('fJob').value = sessionStorage.getItem('fJob');
            if (sessionStorage.getItem('fStage')) document.getElementById('fStage').value = sessionStorage.getItem('fStage');
            if (sessionStorage.getItem('fStatus')) document.getElementById('fStatus').value = sessionStorage.getItem('fStatus');
            applyFilters();
        }};

        function applyFilters() {{
            // 2. Obtener valores
            const vCap = document.getElementById('fCapsule').value;
            const vJob = document.getElementById('fJob').value;
            const vStage = document.getElementById('fStage').value;
            const vStatus = document.getElementById('fStatus').value;

            // 3. GUARDAR EN MEMORIA (Para que no se borren al recargar)
            sessionStorage.setItem('fCapsule', vCap);
            sessionStorage.setItem('fJob', vJob);
            sessionStorage.setItem('fStage', vStage);
            sessionStorage.setItem('fStatus', vStatus);

            // 4. Lógica de filtrado
            const tr = document.getElementById("mainTable").getElementsByTagName("tr");
            const upCap = vCap.toUpperCase();
            const upJob = vJob.toUpperCase();
            const upStage = vStage.toUpperCase();
            const upStatus = vStatus.toUpperCase();

            for (let i = 1; i < tr.length; i++) {{
                const tds = tr[i].getElementsByTagName("td");
                if (tds.length > 0) {{
                    const tCap = tds[0].textContent || "";
                    const tJob = tds[1].textContent || "";
                    const tStage = tds[2].textContent || "";
                    const tStatus = tds[3].textContent || "";
                    
                    if (tCap.toUpperCase().includes(upCap) && 
                        tJob.toUpperCase().includes(upJob) && 
                        tStage.toUpperCase().includes(upStage) && 
                        (upStatus === "" || tStatus.toUpperCase().includes(upStatus))) {{
                        tr[i].style.display = "";
                    }} else {{ 
                        tr[i].style.display = "none"; 
                    }}
                }}
            }}
        }}
    </script>
</body>
</html>"""
    
    with open(dash_path, "w", encoding='utf-8') as f:
        f.write(html_content)

    # -----------------------------------------------------------
    # 3. ACTUALIZAR ÍNDICE
    # -----------------------------------------------------------
    # (El resto del código de actualización del índice se mantiene igual, ya funciona bien)
    
    tag_class = "tag-mh" if "MH" in str(architecture) else "tag-sdv"
    new_row = f"""
    <tr id="pipe-{pipeline_id}">
        <td><b class="pipeline-id">#{pipeline_id}</b></td>
        <td><span class="tag {tag_class}">{architecture}</span></td>
        <td><b>{scope}</b></td>
        <td>{start_time}</td>
        <td><a href="{dash_filename}" class="btn-view">Ver Dashboard</a></td>
    </tr>"""

    mode = "r+" if os.path.exists(index_path) else "w+"
    try:
        with open(index_path, mode, encoding='utf-8') as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            content = f.read()
            if not content or MARKER not in content or "<html" not in content:
                content = INDEX_TEMPLATE
                f.seek(0)
            
            if f'id="pipe-{pipeline_id}"' not in content:
                new_content = content.replace(MARKER, f"{new_row}\n{MARKER}")
                f.seek(0)
                f.write(new_content)
                f.truncate()
            
            fcntl.flock(f, fcntl.LOCK_UN)
    except Exception as e:
        print(f"❌ Error índice: {e}")

    # -----------------------------------------------------------
    # 4. EXPORTAR VARIABLE
    # -----------------------------------------------------------
    config_env_path = os.path.join(shared_path, "configs", "config.env")
    if os.path.exists(config_env_path):
        try:
            with open(config_env_path, "a", encoding='utf-8') as f:
                f.write(f"\nexport LIVE_DASHBOARD_PATH='{dash_path}'\n")
        except: pass
    else:
        print(f"❌ ERROR: No existe {config_env_path}")
        sys.exit(1)

if __name__ == "__main__":
    main()
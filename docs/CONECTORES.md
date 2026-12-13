# Herramientas y conectores para que Claude Code haga (casi) todo

Hazlo una sola vez por persona, antes de empezar [`docs/PLAN_1_DIA.md`](PLAN_1_DIA.md). Toma 30-45 min. Los pasos con 👤 los haces tú: Claude no maneja contraseñas, tokens ni aceptación de términos por ti.

**Resumen:** no hace falta ningún conector MCP. Todo se hace con herramientas de línea de comandos que Claude usa solo, más el navegador integrado de la app de escritorio de Claude.

## 1. Claude Code

- **Recomendado: la app de escritorio de Claude (pestaña Code)** en Windows o Mac. Trae un navegador integrado con el que Claude abre la app en `localhost`, mira páginas de Kaggle y saca capturas, sin instalar nada más.
- También sirve Claude Code en terminal (`claude`). Ahí Claude no ve páginas web; las capturas de la app las tomas tú.
- Abre la sesión **en la carpeta del repo clonado** para que Claude lea `CLAUDE.md` y `AGENTS.md`.

## 2. Programas (Claude puede instalarlos con `winget`/`pip` si se lo pides)

| Programa | Para qué | Instalar (Windows) | Comprobar |
|---|---|---|---|
| Git | clonar, commit, push | `winget install Git.Git` | `git --version` |
| GitHub CLI | autenticar el push | `winget install GitHub.cli` | `gh auth status` |
| Python 3.11 | tests, scripts, app | `winget install Python.Python.3.11` | `python --version` |
| Kaggle CLI | lanzar el notebook y bajar salidas | `pip install kaggle` | `kaggle --version` |
| LaTeX | compilar el PDF del paper | `winget install MiKTeX.MiKTeX` (o Tectonic) | `pdflatex --version` |
| Pandoc (opcional) | exportar el paper a Word | `winget install JohnMacFarlane.Pandoc` | `pandoc --version` |
| cloudflared (opcional) | URL pública de la app para la demo | `winget install Cloudflare.cloudflared` | `cloudflared --version` |

Dependencias de Python del repo: `pip install -r requirements.txt -r requirements-exp.txt -r requirements-app.txt` (Claude lo corre).

Con MiKTeX: en la consola de MiKTeX activa "instalar paquetes faltantes: siempre", para que `pdflatex` no se quede esperando una ventana.

## 3. Accesos (👤, una vez)

1. **GitHub:** `gh auth login` (navegador → autorizar). Necesitas permiso de escritura en `sammyragarcia/Paper-tamizaje-de-glaucoma-con-retina-RETFound-y-QSVM`; si no lo tienes, pídeselo a quien administra el repo.
2. **Kaggle:**
   - Cuenta con **teléfono verificado** (Settings → Phone verification). Sin eso no hay GPU ni Internet en los notebooks.
   - Settings → API → **Create New Token**. Guarda el archivo descargado como `%USERPROFILE%\.kaggle\kaggle.json`. Prueba: `kaggle kernels list --mine`.
3. **Hugging Face:**
   - Entra a `https://huggingface.co/YukunZhou/RETFound_mae_natureCFP` y acepta las condiciones de uso (licencia CC BY-NC 4.0).
   - Settings → Access Tokens → crea un token de **lectura**.
   - En Kaggle: Settings del notebook → **Add-ons → Secrets** → agrega `HF_TOKEN` con ese valor. (Se hace en el primer lanzamiento; ver Fase 1 del plan.)
   - Para la app local: define `HF_TOKEN` en tu terminal o en tus variables de entorno de Windows. No lo pegues en el chat ni lo guardes en el repo.

## 4. Conectores MCP

Ninguno es obligatorio. Si ya los tienes, estos ayudan:

| Conector | Para qué | ¿Hace falta? |
|---|---|---|
| Navegador integrado (app de escritorio) | Ver la app en `localhost`, capturas, revisar la página del notebook en Kaggle | Recomendado (viene incluido) |
| Claude in Chrome | Lo mismo pero en tu Chrome con tu sesión de Kaggle abierta | Opcional |
| Google Drive | Compartir el PDF final con el equipo o los profesores | Opcional |

No hace falta conector de GitHub (se usa `gh`) ni de Kaggle (se usa la CLI).

## 5. Comprobación rápida

Pídele a Claude: *"Revisa que tengo todo lo de docs/CONECTORES.md"*. Debe correr esto y reportar lo que falte:

```powershell
git --version; gh auth status; python --version; kaggle kernels list --mine --page-size 1; pdflatex --version
```

## Lo que siempre queda manual

- Crear cuentas y tokens, aceptar términos (GitHub, Kaggle, Hugging Face).
- Verificar el teléfono en Kaggle y activar el secreto `HF_TOKEN` en el notebook.
- Leer y aprobar el PDF final.
- Enviar el paper (TechRxiv u otro).

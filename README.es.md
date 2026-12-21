# Asistente de conocimiento empresarial

Aplicación bilingüe de consulta de documentos con FastAPI, React, SQLite, PostgreSQL/pgvector opcional y compatibilidad con Ollama y OpenAI.

[English](README.md) · [Arquitectura y entrevista](ARCHITECTURE.md)

## Funcionalidades

- Registro, inicio y cierre de sesión. Contraseñas con PBKDF2 y tokens opacos con expiración.
- Carga de PDF con texto, DOCX, XLSX, TXT, Markdown y CSV (máximo 10 MB).
- Permisos por documento: privado o compartido con usuarios registrados; filtrado antes de la búsqueda.
- Consultas con citas de página, párrafo, sección o fila, historial personal y abstención cuando no hay evidencia.
- Modo demo extractivo y léxico sin IA externa; modos Ollama y OpenAI con embeddings y generación de respuestas.
- Interfaz en inglés/español y manual ficticio para pruebas reproducibles.

## Instalación rápida

Requiere Python 3.12 y Node.js 22+. Clona el repositorio, crea y activa el entorno virtual, instala las dependencias de Python y copia .env.example a .env. En Windows PowerShell:

```powershell
git clone https://github.com/Gutti22/enterprise-rag-assistant.git
cd enterprise-rag-assistant
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
cd frontend
npm ci
npm run build
cd ..
uvicorn app.main:app --env-file .env --host 127.0.0.1 --port 8000
```

Abre http://127.0.0.1:8000, crea una cuenta y carga el manual de ejemplo. Pregunta “¿Cuántos días de vacaciones pagadas?”. La documentación API está en /docs.

## Proveedores

- Demo: `AI_PROVIDER=demo`, sin llamadas externas. No simula usar un LLM.
- Ollama: instala Ollama, ejecuta `ollama pull llama3.2` y `ollama pull nomic-embed-text`, configura `AI_PROVIDER=ollama`.
- OpenAI: configura `AI_PROVIDER=openai` y la clave en tu .env local. Puede tener costo por consumo. Nunca publiques credenciales.
- Docker: copia .env.example a .env y ejecuta `docker compose up --build`. Para Ollama en Docker, usa `docker compose --profile ollama up -d --build` y descarga los modelos con `docker compose exec ollama ollama pull <modelo>`.

En Docker, pgvector calcula similitud sobre candidatos filtrados; SQLite conserva metadatos, permisos y caché de vectores. En instalación local no se necesita PostgreSQL.

## Pruebas y evaluación

```bash
python -m unittest discover -s tests -v
python evaluate.py --output evaluation-results.json
```

Hay 55 preguntas de evaluación (50 variantes contestables sobre diez hechos ficticios y 5 sin respuesta). La métrica comprueba texto esperado y existencia de citas, no la precisión general de la IA. GitHub Actions automatiza pruebas y compilación.

## Limitaciones

Aplicación de portafolio local, sin OCR, SSO, escaneo de malware, separación por empresas ni un índice vectorial permanente de producción. Las citas de un LLM deben revisarse. Los proveedores reales y Docker requieren configuración y no se probaron en el entorno de desarrollo. No envíes documentos confidenciales a un proveedor externo sin autorización.

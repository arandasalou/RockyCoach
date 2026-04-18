# RockyCoach

Bot de Telegram que actúa como coach motivacional estilo Rocky Balboa. Funciona **100% gratis** usando Groq para la IA, Edge-TTS (Microsoft) para la voz, RSS para noticias y SQLite para persistencia. Diseñado para desplegarse **24/7** en el plan gratuito de Fly.io.

## Features

- **Long polling** (no necesita URL pública ni webhooks).
- **LLM**: Groq + Llama 3.3 70B Versatile (gratis con cuenta dev).
- **TTS gratis**: Edge-TTS (voces naturales en español, sin API key).
- **Noticias vía RSS** con caché TTL de 15 minutos.
- **SQLite async** (`aiosqlite`) con WAL para escrituras concurrentes.
- **Polymarket** para identificar oportunidades con rendimiento > 25%.
- **Google Fit opcional** (desactivado por defecto).
- **Scheduler diario** (APScheduler) con timezone configurable.
- **Reintentos** con backoff exponencial en llamadas al LLM (`tenacity`).
- **Config tipada** con `pydantic-settings`.
- **Shutdown graceful** (SIGINT/SIGTERM).

## Estructura

```
RockyCoach_fixed/
├── main.py                      # Entry point (long polling, DI, graceful shutdown)
├── Dockerfile                   # Imagen slim Python 3.12
├── fly.toml                     # Config Fly.io (free tier)
├── requirements.txt
├── .env.example
├── .dockerignore
├── .gitignore
└── rocky_bot/
    ├── config.py                # pydantic-settings + ROCKY_SYSTEM_PROMPT
    ├── handlers/
    │   ├── __init__.py          # ALL_ROUTERS
    │   ├── start_handler.py     # FSM de registro
    │   ├── voice_handler.py     # /voz (TTS)
    │   ├── training_handler.py  # /entreno
    │   ├── nutrition_handler.py # /nutricion
    │   ├── finances_handler.py  # /finanzas
    │   ├── investments_handler.py # /inversiones
    │   ├── google_fit_handler.py  # /conectar_fit
    │   ├── news_handler.py      # /noticias [categoria]
    │   └── generic_message_handler.py # texto libre → LLM
    ├── services/
    │   ├── llm_service.py       # Groq AsyncClient + tenacity
    │   ├── tts_service.py       # edge-tts
    │   ├── user_profile.py      # aiosqlite + WAL
    │   ├── scheduler_service.py # APScheduler async
    │   ├── polymarket_service.py
    │   ├── google_fit_service.py# opcional (feature flag)
    │   ├── data_integration_service.py
    │   └── data_sources.py
    └── utils/
        └── web_scraper.py       # RSS + cache TTL
```

## Quickstart local

Requiere Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edita .env con TELEGRAM_TOKEN y GROQ_API_KEY
python main.py
```

Si todo va bien verás `Bot listo. Esperando mensajes vía long polling...` y podrás escribir a tu bot en Telegram.

## Configuración (.env)

| Variable | Obligatorio | Default | Descripción |
|---|---|---|---|
| `TELEGRAM_TOKEN` | sí | — | Token del bot (BotFather). |
| `GROQ_API_KEY` | sí | — | API key de Groq (console.groq.com). |
| `GROQ_MODEL` | no | `llama-3.3-70b-versatile` | Modelo Groq. |
| `LLM_TEMPERATURE` | no | `0.7` | Creatividad del LLM. |
| `LLM_MAX_TOKENS` | no | `600` | Longitud máxima por respuesta. |
| `TTS_VOICE` | no | `es-ES-AlvaroNeural` | Voz edge-tts. |
| `TTS_RATE` | no | `+10%` | Velocidad. |
| `TTS_PITCH` | no | `-5Hz` | Tono. |
| `DB_PATH` | no | `rockycoach.db` | Ruta SQLite. En Fly.io usa `/data/rockycoach.db`. |
| `DAILY_SUMMARY_HOUR` | no | `9` | Hora por defecto del resumen diario. |
| `DAILY_SUMMARY_TIMEZONE` | no | `Europe/Madrid` | Zona horaria del scheduler. |
| `ENABLE_GOOGLE_FIT` | no | `false` | Activa OAuth + servidor HTTP lateral. |
| `GOOGLE_CLIENT_ID` | si GF activo | — | OAuth client id. |
| `GOOGLE_CLIENT_SECRET` | si GF activo | — | OAuth client secret. |
| `GOOGLE_REDIRECT_URI` | si GF activo | — | `https://tu-app.fly.dev/callback`. |
| `LOG_LEVEL` | no | `INFO` | Nivel de logging. |

## Comandos

- `/start` — registra o reactiva tu perfil (FSM guiado).
- `/entreno` — rutina del día personalizada.
- `/nutricion` — consejo nutricional.
- `/finanzas` — consejo financiero personal.
- `/inversiones` — oportunidad Polymarket + consejo (incluye disclaimer).
- `/noticias [categoria]` — titulares RSS (`general`, `tecnologia`, `finanzas`, `deportes`).
- `/voz` — sintetiza texto a audio (responde a un mensaje o `/voz texto aquí`).
- `/conectar_fit` — URL OAuth Google Fit (si está habilitado).

Cualquier mensaje de texto fuera de un comando va al LLM con contexto del perfil.

## Deploy en Fly.io (gratis, 24/7)

Requiere `flyctl` instalado: https://fly.io/docs/flyctl/install/

```bash
# 1) Login
fly auth login

# 2) Crear la app (no desplegar aún, copia fly.toml local)
fly launch --no-deploy --copy-config --name rockycoach-<tu-sufijo>

# 3) Volumen persistente para SQLite
fly volumes create rockycoach_data --region mad --size 1

# 4) Secrets (no se versionan en git)
fly secrets set \
  TELEGRAM_TOKEN="123:ABC..." \
  GROQ_API_KEY="gsk_..."

# 5) Deploy
fly deploy

# 6) Logs en vivo
fly logs
```

El bot queda corriendo permanentemente (`min_machines_running = 1` implícito porque usamos long polling sin HTTP). Fly.io permite 1 máquina shared-cpu-1x con 256 MB siempre viva en su plan gratuito, más que suficiente.

### Activar Google Fit (opcional)

1. Descomenta el bloque `[http_service]` en `fly.toml`.
2. `fly secrets set ENABLE_GOOGLE_FIT=true GOOGLE_CLIENT_ID=... GOOGLE_CLIENT_SECRET=... GOOGLE_REDIRECT_URI=https://<tu-app>.fly.dev/callback`
3. `fly deploy`

## Desarrollo

```bash
# Compilación rápida (sanity check sintaxis)
python -m compileall -q main.py rocky_bot

# Listar voces edge-tts disponibles en español
python -c "import asyncio; from rocky_bot.services.tts_service import TTSService; print(asyncio.run(TTSService.list_spanish_voices()))"
```

## Seguridad y privacidad

- Tokens y API keys sólo vía variables de entorno.
- `ALLOWED_FIELDS` en `UserProfileService` evita inyecciones SQL por claves.
- SQLite con WAL y timeouts async; escrituras no bloquean lecturas.
- Google Fit es 100% opt-in; si no se configura, los métodos devuelven `""` sin inventar datos falsos.

## Disclaimer

Los consejos financieros/inversión son educativos. **No es asesoramiento financiero.** Decide siempre con tu propio criterio.

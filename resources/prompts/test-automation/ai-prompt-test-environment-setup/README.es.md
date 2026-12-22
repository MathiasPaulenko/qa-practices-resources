# Prompt de IA: Documentación de Entornos de Testing

Recursos complementarios para [Prompt de IA: Documentación de Entornos de Testing](https://qapractices.com/es/prompts/ai-prompt-test-environment-setup/).

## Contenido

- `docker-compose.yml` — postgres 15.4, redis 7.2 y mailhog con health checks; puertos desplazados +1000 para evitar colisiones.
- `seed.sh` — corre migraciones y carga los fixtures anonimizados, luego imprime conteos.
- `verify.sh` — chequeo smoke de todos los servicios; falla rápido ante el primer problema.

## Uso

```bash
docker compose up -d
./seed.sh
./verify.sh
```

Saca los secretos del vault del equipo — nunca commitees valores reales.

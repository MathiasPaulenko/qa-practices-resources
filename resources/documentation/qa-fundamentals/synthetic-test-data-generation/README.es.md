# Generación de Datos de Prueba Sintéticos — Companion

El script ejecutable de la guía [Generación de Datos de Prueba Sintéticos](https://qapractices.com/es/documentation/synthetic-test-data-generation/) en QAPractices.com.

## Archivos

| Archivo | Qué hace |
| --- | --- |
| `generate_users.py` | Genera 1.000 registros de usuario sembrados (id, email, country, created_at) con Faker 25 y los escribe en `users.csv`. |

## Requisitos

```bash
pip install faker==25.0.0 pandas==2.2.0
```

## Uso

```bash
python generate_users.py   # escribe users.csv — salida idéntica en cada corrida
```

- `Faker.seed(12345)` hace el dataset determinista: mismo script, mismo CSV, en cualquier máquina. Cambia la semilla cuando intencionalmente quieras un fixture distinto, y regístrala en el test que consume el archivo.
- Para otros locales pasa el locale al constructor, p. ej. `Faker('pt_BR')`.

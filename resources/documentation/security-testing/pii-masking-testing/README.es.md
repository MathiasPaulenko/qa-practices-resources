# Pruebas de Enmascaramiento de PII — companion ejecutable

Repositorio companion de la guía de QAPractices
[Pruebas de Enmascaramiento de PII](https://qapractices.com/es/documentation/pii-masking-testing/)
([English version](https://qapractices.com/documentation/pii-masking-testing/)).

El ejemplo verifica un pipeline de enmascaramiento con dos controles: un fixture que debe generar detecciones y una exportación enmascarada que debe quedar limpia.

## Estructura

```text
control-fixture.csv   fixture de control positivo con filtraciones deliberadas y valores falsos .test
masked-export.csv     fixture limpio con el mismo esquema después del enmascaramiento
test_no_pii.py        escáner residual de PII en Python 3.12 para pytest 9.2.0
github-actions.yml    ejemplo de job de CI; copia los pasos en el workflow de tu repositorio
```

## Ejecutar localmente

```bash
python -m pip install pytest==9.2.0
python -m pytest test_no_pii.py -q
```

Resultado esperado: ambas pruebas pasan. La primera demuestra que el escáner detecta las filtraciones conocidas del fixture de control; la segunda demuestra que el fixture enmascarado no tiene valores residuales detectables.

No apuntes el ejemplo a una exportación de producción. Genera una exportación enmascarada temporal, escanéala en un workspace aislado, oculta valores en claro en los logs y borra el workspace al terminar.

# Testing de Sistemas Anti-Cheat — Companion

Comprobaciones de referencia del lado servidor usadas en el artículo
[Testing de Sistemas Anti-Cheat](https://qapractices.com/es/test-cases/anti-cheat-system-testing-test-cases/):

- `validate_move` — marca actualizaciones de posición más rápidas de lo que
  permite el modelo de física, con margen de jitter para no marcar a
  jugadores con latencia alta.
- `aim_snap_rate` — fracción de snaps de mira por debajo de un umbral
  humanamente plausible (métrica del TC-02).
- `bans_missing_evidence` — helper de auditoría equivalente a la consulta
  SQL del artículo: cada ban necesita score de confianza y enlace de
  replay (TC-07).
- `behavioral_score` / `flag_rate` — el score de confianza y los helpers de
  tasa de marcado detrás de la capa estadística del TC-06.

`make_fp_threshold_sweep.py` construye el dataset del TC-06: un conjunto
sintético etiquetado (200 muestras cheater, 200 clean, 50 skilled-clean)
con seed fija, y luego recorre el umbral de marcado reportando detección
frente a tasa de falsos positivos por cohorte. Las salidas son
deterministas: `fp_threshold_sweep.json` y los SVG desktop/móvil que el
artículo incrusta.

`make_score_distribution.py` reutiliza el mismo dataset y renderiza el
rug plot de scores por muestra (SVG desktop/móvil) que muestra dónde cae
cada cohorte respecto a la zona de marcado.

## Ejecutar

```bash
pip install -r requirements.txt
python make_fp_threshold_sweep.py   # regenera JSON + SVGs del barrido
python make_score_distribution.py   # regenera los SVG de distribución
pytest tests/                        # 10 checks, ~0.2s
```

Casos cubiertos: TC-01 (speed hack), el caso edge de latencia alta,
TC-02 (tasa de snap de aimbot), TC-06 (trade-off FP/FN estadístico) y
TC-07 (auditoría de evidencia de bans).

Candidatos a sabotaje para verificación:
`test_lower_threshold_catches_more_cheaters_but_bans_skilled` falla si
cambia la distribución skilled-clean (el trade-off de FP es la afirmación
medible); `test_auto_ban_threshold_never_flags_skilled` falla si el punto
seguro de 0.80 deja de serlo.

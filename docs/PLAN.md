# Plan de trabajo: altura de maíz con dron (Finca La Lorenza)

Versión compartible (con diagrama): <https://claude.ai/artifact/9JdECiNmjYFxnjxdiTworH> · 2026-12-11

## Objetivo

Medir la altura del maíz con el vuelo del 4-sep-2026, usando como terreno el vuelo de mayo, cuando los lotes estaban sin cultivo: **CHM = MDS (septiembre) − MDT (mayo)**. Todo con software libre: OpenDroneMap reemplaza a Metashape y el resto corre en Python (local o Colab).

## Estrategia

```
Vuelo 8-may (sin cultivo) ──► MDT A (MDS de mayo sin objetos) ─┐
Fotos RGB 4-sep ──► OpenDroneMap ──► MDS sept + nube .laz ─────┼─► Corregistro y validación del cero ─► CHM ─┐
Ortho V13 4-sep ──► NDVI, NDRE, GNDVI ─────────────────────────┴───────────────────────────────────────────┴─► Métricas y correlaciones
```

Los MDT B (suelo visible en septiembre) y C (filtro CSF sobre la nube) no reemplazan al A: sirven para comprobar que el suelo no cambió entre fechas.

## Pasos

1. **Paso 0:** OpenDroneMap con las 161 fotos RGB → MDS, ortho, nube `.laz`.
2. **Paso 1:** grilla común EPSG:9377 de 5 cm, con NoData y alfa enmascarados.
3. **Paso 2:** MDT A desde el MDS de mayo, sin casas, árboles ni pasto.
4. **Paso 3:** corregistro vertical mayo/septiembre en zonas estables.
5. **Paso 4:** MDT B y MDT C de control.
6. **Paso 5:** validación del cero en suelo reservado (meta: 0 ± 2–5 cm).
7. **Paso 6:** CHM y métricas por parcela (media, mediana, DE, P90, P95, P98, cobertura).
8. **Paso 7:** correlaciones con NDVI/NDRE/GNDVI y con datos de campo (R², RMSE, MAE).

## Lo que necesitamos del equipo

- [ ] Polígonos de parcelas con `plot_id`
- [ ] Alturas de campo por parcela, con fecha
- [ ] Zonas estables (vía asfaltada, techos)
- [ ] Parches de suelo desnudo para validar
- [ ] Ejes de caminos y calles internas
- [ ] Confirmar fecha y orden de bandas de V13
- [ ] Vuelo 9 y fotos crudas de los vuelos 1–12 (alturas en varias fechas)

## Riesgos

| Riesgo | Mitigación |
|---|---|
| El suelo cambió entre mayo y septiembre (labranza, aporque) | Validar con suelo de septiembre; comparar con MDT B y C |
| Desfase vertical Metashape / ODM | Corregistro en zonas estables |
| Maíz seco con hojas delgadas, mal reconstruidas | Usar P95/P98; nube de alta calidad |
| Sin polígonos ni datos de campo | Celdas automáticas de 5 m mientras tanto |

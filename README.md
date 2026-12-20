# Supply Chain Inventory Optimizer

Herramienta en Python para calcular políticas óptimas de reposición de inventario bajo demanda incierta, integrando **Clasificación ABC**, **Lote Económico de Pedido (EOQ)**, **Stock de Seguridad** y **Punto de Reorden (ROP)**.

Diseñada sin dependencias externas (solo librería estándar de Python 3) para facilitar su ejecución, auditoría e integración en flujos de análisis de datos o Power BI.

## Qué problema resuelve
En operaciones y cadena de suministro, definir políticas de reposición de forma manual genera dos costos opuestos: **quiebres de stock** por pedidos tardíos o **sobrecostos financieros** por exceso de inventario. Este proyecto automatiza el cálculo cuantitativo por SKU a partir de datos históricos y parámetros de costo.

## Modelos implementados
- **Clasificación ABC:** Priorización por valor de consumo anual ($D \cdot c$).
- **EOQ (Economic Order Quantity):**
  $$\text{EOQ} = \sqrt{\frac{2 \cdot D \cdot S}{H}}$$
- **Stock de Seguridad (demanda estocástica):**
  $$SS = Z_{\text{CSL}} \cdot \sigma_d \cdot \sqrt{L}$$
  Calculado mediante la función inversa normal estándar (`statistics.NormalDist`) para cualquier nivel de servicio objetivo (ej. 95% o 99%).
- **Punto de Reorden (ROP) y Alerta Operativa:**
  $$\text{ROP} = (\mu_d \cdot L) + SS$$
  Genera alertas automáticas (`REORDER_NOW` vs. `OK`) al comparar el stock disponible contra el punto de reorden.

## Estructura del proyecto
```text
supply-chain-inventory-optimizer/
├── data/
│   └── sample_inventory.csv      # Dataset sintético de 12 SKUs
├── src/
│   ├── __init__.py
│   └── optimizer.py              # Lógica ABC, EOQ, SS, ROP y exportación CSV
├── tests/
│   └── test_optimizer.py         # Pruebas unitarias (unittest)
├── main.py                       # Interfaz CLI
└── README.md
```

## Cómo ejecutarlo
```bash
# 1. Correr optimización sobre el dataset de ejemplo (nivel de servicio 95%)
python main.py --service-level 0.95

# 2. Correr pruebas unitarias
python -m unittest discover -s tests -v
```

La tabla resultante se exporta automáticamente a `output/inventory_policy.csv`, lista para visualizarse en Excel o Power BI.

---
**Autor:** [Brandon Oliva Subiabre](https://www.linkedin.com/in/brandon-oliva-subiabre/) — Ingeniería Civil Industrial (UNAB)

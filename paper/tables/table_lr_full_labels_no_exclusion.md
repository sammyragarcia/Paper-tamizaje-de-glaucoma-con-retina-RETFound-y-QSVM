| Test | Embedding | AUC [IC 95 %] | Sensibilidad | Especificidad obtenida | n (positivos) |
|---|---|---|---|---|---|
| PAPILA | RETFound | 0.824 [0.772, 0.872] | 0.241 | 0.988 | 420 (87) |
| PAPILA | DINOv2 | 0.814 [0.753, 0.868] | 0.218 | 1.000 | 420 (87) |
| AIROGS-light-v2 test | RETFound | 0.937 [0.920, 0.953] | 0.761 | 0.935 | 770 (385) |
| AIROGS-light-v2 test | DINOv2 | 0.908 [0.888, 0.929] | 0.636 | 0.919 | 770 (385) |

*LR con el 100 % de las etiquetas: un solo subconjunto, así que las 5 semillas coinciden. IC 95 % por bootstrap de imágenes. Generado por src/make_tables.py; no editar a mano.*

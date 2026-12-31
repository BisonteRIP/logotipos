# Od. Elibeth Villalobos · Identidad visual

Identidad de marca para la **Od. Elibeth Villalobos, Odontóloga**: logotipo original, manual, papelería lista para imprenta, avatares y portadas para redes, sellos y maquetas.

Todo el material vive en [`identidad-visual/`](identidad-visual/); las piezas de origen están en [`referencias/`](referencias/).

## Contenido

| Carpeta | Qué contiene |
|---|---|
| `identidad-visual/manual-de-identidad.pdf` | Manual de 13 páginas: logo, medidas, color, tipografía, usos, sellos y maquetas |
| `identidad-visual/01-logos/` | Principal, horizontal, símbolo y símbolo reforzado; en color, rosa profundo, blanco y negro |
| `identidad-visual/02-papeleria/` | PDF en tamaño real: tarjetas (con troquel de esquinas redondeadas), tarjeta de cita, récipe, consentimiento, hoja membretada |
| `identidad-visual/03-redes/` | Avatar, publicación 4:5, historia y favicon |
| `identidad-visual/04-destacadas/` | 8 portadas de historias destacadas en versión pastel y oscura |
| `identidad-visual/05-sellos/` | 7 sellos a una tinta, tamaño real |
| `identidad-visual/06-maquetas/` | Simulaciones generadas con IA (solo ilustrativas) |
| `identidad-visual/_generador/` | Código, fuentes y datos con los que se genera todo |

Lee [`identidad-visual/LEEME.md`](identidad-visual/LEEME.md) antes de imprimir o fabricar: incluye las notas para la imprenta, las correcciones de texto y lo que queda pendiente.

## Pendiente antes de producir

1. Página web y correo definitivos (hoy son de referencia).
2. Código QR a reemplazar: hoy lleva el de referencia, tomado del material original.
3. Cédula, COV y MPPS para los sellos profesionales.
4. Aprobación del texto del consentimiento informado por parte de la doctora.

## Regenerar los archivos

```bash
cd identidad-visual
python3 -m venv .venv && .venv/bin/pip install fonttools uharfbuzz
.venv/bin/python _generador/generar.py
```

Requiere `rsvg-convert` (librsvg). Los datos de contacto y los valores de referencia se editan al inicio de `_generador/generar.py`.

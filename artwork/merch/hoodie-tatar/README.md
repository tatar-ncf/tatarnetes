# Hoodie "Tatar with a kushak"

A hoodie with a patchwork appliqué character on the chest: a young Tatar man in a
relaxed three-quarter pose, holding a piala of tea and an echpochmak. Every garment
element is a different real fabric (cotton velvet tiubeteika with gold chain-stitch
tulips, milk linen shirt with red cross-stitch, wool kamzol with metal coin buttons,
striped twill trousers, mosaic-leather ichigi). The woven kushak is tied at the hip and
its fringed ends hang free below the knee. A small satin-stitch `tatarnetes` wordmark
sits under the figure; a woven TNCF label is set into the hem.

The workshop documentation is in Russian.

## Files

| Path | Contents |
|---|---|
| `techpack-hoodie-tatar.pdf` | Tech pack: placement per size, colourways and contrast, bill of materials, embroidery spec, appliqué method and order of operations, 3D elements, care and tests, QC, open points |
| `art/figure-assembly-1to1.svg/.pdf` | Assembled figure at 1:1 with piece numbers (= layer order), cut lines, 3D parts, bartacks |
| `art/pieces-1to1.svg` | Every piece separately at 1:1 with finished line, cut line (+1.5 mm) and turned-edge allowance (+5 mm) |
| `embroidery/embroidery-figure-1to1.svg/.pdf` | Machine-embroidery artwork: placement lines, visible satin borders, all detail stitching, thread legend |
| `embroidery/embroidery-wordmark-1to1.svg/.pdf` | `tatarnetes` wordmark at 1:1 in both thread colours |
| `cutting/cutting-templates-a4.pdf`, `-a3.pdf` | Tiled 1:1 cutting templates with overlap, tile codes and scale-check squares |
| `mockups/` | Hoodie in six colours, overview sheet, crewneck knit variant, close-ups of the kushak, face and wordmark |
| `src/` | Python sources: one geometry drives mockups, artwork, templates and the tech pack |

## Rebuild

```sh
./build.sh
```

Needs Python 3, `rsvg-convert`, ImageMagick and the Lato font; Python packages are
installed into `.venv/`.

## License

Apache License 2.0.

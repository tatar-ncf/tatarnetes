# Tiubeteika "tatarnetes"

A classic Kazan tiubeteika (kälapüş) has a flat round crown and a straight cylindrical
band. This one is made of dark green cotton velvet and embroidered in gold metallic
thread with lälä tulips and islimi scrolls. The front of the band carries the lowercase
`tatarnetes` wordmark in the same lettering as the hoodie. The centre of the crown carries
the Kubernetes logo, taken unchanged from the official vector in
[cncf/artwork](https://github.com/cncf/artwork/tree/main/projects/kubernetes/icon/color)
and stitched in its official colours: a blue heptagon with a white wheel and outline.

The workshop documentation is in Russian.

## Files

| Path | Contents |
|---|---|
| `techpack-tiubeteika.pdf` | Tech pack: sizes 54–62 and cut dimensions, bill of materials, threads, stitch types and densities, placement, stiffening and lining, order of operations, care, QC checklist, open points |
| `mockups/` | Three-quarter front, front-left and back views on a head form, top view, close-ups of the wordmark and the Kubernetes logo |
| `patterns/patterns-all-sizes-1to1.svg/.pdf` | Nested 1:1 patterns for head sizes 54–62: crown, band, lining (with optional quilting lines), buckram |
| `cutting/cutting-templates-a4.pdf`, `-a3.pdf` | The same patterns tiled onto A4 and A3 with overlap, tile codes and scale-check squares |
| `embroidery/embroidery-all-sizes-1to1.pdf` | Band and crown embroidery at 1:1 for every size |
| `embroidery/embroidery-band-57-1to1.svg`, `embroidery-crown-57-1to1.svg` | Vector artwork of the base size for the digitiser |
| `embroidery/embroidery-logos-1to1.svg/.pdf` | Wordmark and Kubernetes logo alone at 1:1 |
| `assets/k8s/` | Official Kubernetes icons downloaded from cncf/artwork |
| `src/` | Python sources: one layout drives the mockups, the embroidery files, the patterns and the tech pack |

## Rebuild

```sh
./build.sh
```

Needs Python 3, `rsvg-convert`, ImageMagick, `pdftoppm` and the Lato font; Python
packages are installed into `.venv/`.

## License

Apache License 2.0. The Kubernetes logo belongs to The Linux Foundation and is used
under the CNCF trademark and artwork guidelines.

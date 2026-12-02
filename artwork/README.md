# Artwork

Production files for Tatarnetes merchandise. Each item comes with a tech pack a sewing workshop can quote and sew from, 1:1 patterns, embroidery artwork, tiled cutting templates and mockups. The workshop documents are in Russian; the sources are Python + SVG and rebuild everything with `./build.sh`.

| Item | What it is | Start with |
|---|---|---|
| [`merch/hoodie-tatar/`](merch/hoodie-tatar/) | Hoodie with a patchwork appliqué Tatar man on the chest: every garment element is a separate real fabric, the woven kushak hangs free below the knee. Gold `tatarnetes` wordmark under the figure, white wordmark on the left sleeve. Six colourways and a crewneck variant. | `techpack-hoodie-tatar.pdf`, `mockups/` |
| [`merch/tiubeteika-tatar/`](merch/tiubeteika-tatar/) | Dark green velvet Kazan tiubeteika with gold tulip and islimi embroidery, the `tatarnetes` wordmark on the front of the band and the Kubernetes logo on the crown. Head sizes 54–62. | `techpack-tiubeteika.pdf`, `mockups/` |

## Using the files

- **To have an item made**, send the workshop the tech pack PDF, the cutting templates (`cutting/*.pdf`, print at 100 % and check the scale square) and the embroidery files (`embroidery/*.pdf` or `.svg`). The embroidery digitiser turns the artwork into machine files (DST, PES); the tech pack lists thread numbers, stitch types and densities. Open points the workshop has to decide are listed at the end of each tech pack.
- **To change a design**, edit the sources in `src/` and run `./build.sh` in the item folder. One geometry drives the mockups, the patterns, the embroidery artwork and the tech pack, so they stay consistent.
- **Colours** are given as hex with the closest Pantone TCX and Madeira/Gunold thread numbers; confirm them against physical swatches (lab dip) before production.

## Trademarks

Kubernetes is a registered trademark of The Linux Foundation. The Kubernetes logo in `merch/tiubeteika-tatar/assets/k8s/` is the official file from [cncf/artwork](https://github.com/cncf/artwork), used unmodified under the [Linux Foundation trademark guidelines](https://www.linuxfoundation.org/legal/trademark-usage).

## See also

The New Year pack (a wallpaper for every day of 2027, Telegram stickers and emoji, chat themes, Slack emoji) lives in [tatar-ncf/tatarnetes-2027](https://github.com/tatar-ncf/tatarnetes-2027).

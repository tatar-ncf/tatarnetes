import sys, subprocess
sys.path.insert(0, 'src')
import design as D, render as R
def write(path, bg, cw, real=True, scale=5):
    defs, body = R.figure_svg(D.CW_BY_KEY[cw] if cw else None, realistic=real)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{D.ART_W*scale}" height="{D.ART_H*scale}" viewBox="0 0 {D.ART_W} {D.ART_H}">
<defs>{R.texture_defs()}{defs}</defs><rect width="100%" height="100%" fill="{bg}"/>{body}</svg>'''
    open(path+'.svg','w').write(svg)
    subprocess.run(['rsvg-convert', path+'.svg', '-o', path+'.png'], check=True)
write('build/prev_black', '#1d1d1f', 'black')
write('build/prev_flat', '#ffffff', None, real=False)

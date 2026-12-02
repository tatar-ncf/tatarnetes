"""Mockups: the band and crown textures are wrapped onto a cylinder (orthographic camera)."""
import base64
import io
import math
import os
import subprocess

import numpy as np
from PIL import Image

import art
import design as D

ROOT = D.ROOT
TEX_PX = 10.0   # texture px per mm


def load(path):
    return np.asarray(Image.open(path).convert("RGBA")).astype(np.float32) / 255.0


def sample(tex, u, v):
    """Bilinear sampling, u,v in pixels."""
    h, w = tex.shape[:2]
    u = np.clip(u, 0, w - 1.001)
    v = np.clip(v, 0, h - 1.001)
    x0, y0 = np.floor(u).astype(int), np.floor(v).astype(int)
    fx, fy = (u - x0)[..., None], (v - y0)[..., None]
    a = tex[y0, x0] * (1 - fx) + tex[y0, x0 + 1] * fx
    b = tex[y0 + 1, x0] * (1 - fx) + tex[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


def project(size, elev_deg=22.0, yaw_deg=24.0, px=8.0, ss=2, band=None, crown=None):
    """Return RGBA image (uint8) of the hat and the screen-space frame (origin, px)."""
    R, H, L = D.crown_r(size), D.BAND_H, D.band_len(size)
    e, psi = math.radians(elev_deg), math.radians(yaw_deg)
    band = band if band is not None else load(os.path.join(ROOT, "build", "band_tex.png"))
    crown = crown if crown is not None else load(os.path.join(ROOT, "build", "crown_tex.png"))
    m = 4.0
    x0, x1 = -R - m, R + m
    y0 = -H * math.cos(e) - R * math.sin(e) - m
    y1 = R * math.sin(e) + m
    P = px * ss
    W_, H_ = int((x1 - x0) * P), int((y1 - y0) * P)
    xs = x0 + (np.arange(W_) + 0.5) / P
    ys = y0 + (np.arange(H_) + 0.5) / P
    X, Y = np.meshgrid(xs, ys)
    out = np.zeros((H_, W_, 4), np.float32)
    light = np.array([-0.45, 0.62, 0.64])   # x right, y up, z toward camera
    light /= np.linalg.norm(light)

    # band (front half)
    inside = np.abs(X) < R
    th = np.arcsin(np.clip(X / R, -1, 1))
    d = R * np.cos(th)
    hup = (d * math.sin(e) - Y) / math.cos(e)
    mb = inside & (hup >= 0) & (hup <= H)
    phi = th + psi
    u = (L / 2 + phi / (2 * math.pi) * L) % L * TEX_PX
    v = (H - hup) * TEX_PX
    col = sample(band, u, v)
    nx, nz = np.sin(th), np.cos(th)
    lam = np.clip(nx * light[0] + nz * light[2], 0, 1)
    rim = (1 - np.cos(th)) ** 2
    shade_b = 0.42 + 0.62 * lam
    # velvet: pile catches light at grazing angles, crush darker facing
    col_rgb = col[..., :3] * shade_b[..., None] + rim[..., None] * 0.22
    # ambient occlusion under the crown seam and above the lower edge
    ao = 1 - 0.28 * np.exp(-(H - hup) / 3.0) - 0.18 * np.exp(-hup / 2.5)
    col_rgb *= ao[..., None]
    out[mb, :3] = col_rgb[mb]
    out[mb, 3] = 1

    # crown (top disk)
    pz = (Y + H * math.cos(e)) / math.sin(e)
    r = np.hypot(X, pz)
    mc = r <= R
    theta = np.arctan2(X, pz)
    ph = theta + psi
    tx, ty = r * np.sin(ph), r * np.cos(ph)
    cpx = crown.shape[1] / 2
    ccol = sample(crown, cpx + tx * TEX_PX, cpx + ty * TEX_PX)
    lam_c = light[1]
    # gentle doming: the crown is slightly convex, lighter towards the back-left
    dome = 1 + 0.08 * (-(tx * math.cos(psi)) / R) - 0.1 * (r / R) ** 4
    ccol_rgb = ccol[..., :3] * (0.6 + 0.5 * lam_c) * dome[..., None]
    out[mc, :3] = ccol_rgb[mc]
    out[mc, 3] = 1
    img = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA")
    img = img.resize((W_ // ss, H_ // ss), Image.LANCZOS)
    return img, dict(x0=x0, y0=y0, px=px, R=R, H=H, e=e)


def ellipse_d(R, h, e, front_only=False):
    pts = []
    rng = range(-90, 91, 3) if front_only else range(0, 361, 3)
    for a in rng:
        t = math.radians(a)
        pts.append((R * math.sin(t), -h * math.cos(e) + R * math.cos(t) * math.sin(e)))
    return "M" + " L".join("%.2f,%.2f" % p for p in pts) + ("" if front_only else " Z")


def cord(d, w=2.6):
    return ('<path d="%s" fill="none" stroke="#7a5a10" stroke-width="%.2f" stroke-linecap="round"/>'
            '<path d="%s" fill="none" stroke="#d9a62e" stroke-width="%.2f" stroke-linecap="round"/>'
            '<path d="%s" fill="none" stroke="#fbe7a1" stroke-width="%.2f" stroke-dasharray="0.9 1.1" stroke-linecap="round"/>'
            % (d, w, d, w * 0.72, d, w * 0.32))


def b64(img):
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def headform(R, H, e):
    """Neutral linen head-form below the hat (front view, no features)."""
    top = 0.0  # hat lower edge at front is at y = R sin e (front), head continues below
    hw = R * 0.92
    k = R * 0.99
    head = ("M{a},-10 C{a},40 {a2},80 {b},115 C{b2},140 {c2},158 {c},162 L{d},190 C{e},205 {f},208 {g},245 "
            "L{G},245 C{F},208 {E},205 {D},190 L{C},162 C{C2},158 {B2},140 {B},115 C{A2},80 {A},40 {A},-10 Z").format(
        a=-k, a2=-k * 0.97, b=-k * 0.86, b2=-k * 0.72, c2=-k * 0.5, c=-k * 0.42, d=-k * 0.44, e=-k * 0.7, f=-k * 1.7, g=-k * 2.3,
        A=k, A2=k * 0.97, B=k * 0.86, B2=k * 0.72, C2=k * 0.5, C=k * 0.42, D=k * 0.44, E=k * 0.7, F=k * 1.7, G=k * 2.3)
    return ('<linearGradient id="hf" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#b9b2a5"/>'
            '<stop offset="0.45" stop-color="#e8e3d9"/><stop offset="1" stop-color="#a9a194"/></linearGradient>'
            '<path d="%s" fill="url(#hf)"/>'
            '<path d="M%.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="none" stroke="#8f8779" stroke-width="1" opacity="0.5"/>'
            % (head, -k * 0.42, 162, -k * 0.4, 170, -k * 0.3, 178, -k * 0.38, 186, k * 0.3, 178, k * 0.4, 170, k * 0.42, 162))


def three_quarter(size, out_png, elev=16.0, yaw=24.0, px=8.0, with_head=True, view=None):
    img, f = project(size, elev, yaw, px)
    R, H, e = f["R"], f["H"], f["e"]
    W_, H_ = img.size
    vx, vy, vw, vh = view or (-R * 1.9, -H * math.cos(e) - R * math.sin(e) - 25, R * 3.8, 350 if with_head else
                              H * math.cos(e) + 2 * R * math.sin(e) + 50)
    body = ['<rect x="%g" y="%g" width="%g" height="%g" fill="#efece6"/>' % (vx, vy, vw, vh)]
    body.append('<radialGradient id="bg" cx="0.5" cy="0.35" r="0.7"><stop offset="0" stop-color="#fbfaf7"/>'
                '<stop offset="1" stop-color="#dcd7ce"/></radialGradient>'
                '<rect x="%g" y="%g" width="%g" height="%g" fill="url(#bg)"/>' % (vx, vy, vw, vh))
    if with_head:
        body.append('<g transform="translate(0,%.1f)">%s</g>' % (R * math.sin(e) - 18, headform(R, H, e)))
        # contact shadow of the hat on the head
        body.append('<ellipse cx="0" cy="%.1f" rx="%.1f" ry="%.1f" fill="#000" opacity="0.28" filter="url(#blur)"/>'
                    % (R * math.sin(e) + 2, R * 0.95, R * math.sin(e) * 0.55))
    else:
        body.append('<ellipse cx="0" cy="%.1f" rx="%.1f" ry="%.1f" fill="#000" opacity="0.25" filter="url(#blur)"/>'
                    % (R * math.sin(e) + 4, R * 1.02, R * math.sin(e) * 0.8))
    body.append('<image x="%.3f" y="%.3f" width="%.3f" height="%.3f" href="%s"/>' % (f["x0"], f["y0"], W_ / px, H_ / px, b64(img)))
    body.append(cord(ellipse_d(R + 0.6, H, e)))
    body.append(cord(ellipse_d(R + 0.6, 0, e, front_only=True)))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%g %g %g %g">'
           '<defs><filter id="blur" x="-30%%" y="-30%%" width="160%%" height="160%%"><feGaussianBlur stdDeviation="5"/></filter></defs>%s</svg>'
           % (vw * px, vh * px, vx, vy, vw, vh, "".join(body)))
    p = os.path.join(ROOT, "build", os.path.basename(out_png)[:-4] + ".svg")
    open(p, "w").write(svg)
    subprocess.run(["rsvg-convert", p, "-o", out_png], check=True)


def top_view(size, out_png, px=6.0):
    R = D.crown_r(size)
    m = 30
    crown = os.path.join(ROOT, "build", "crown_tex.png")
    img = Image.open(crown)
    body = ['<rect x="%g" y="%g" width="%g" height="%g" fill="#efece6"/>' % (-R - m, -R - m, 2 * (R + m), 2 * (R + m)),
            '<circle cx="3" cy="5" r="%.1f" fill="#000" opacity="0.3" filter="url(#blur)"/>' % (R + 2),
            '<circle r="%.1f" fill="#0b3520"/>' % (R + 1.6),
            '<image x="%.2f" y="%.2f" width="%.2f" height="%.2f" href="%s"/>' % (-R, -R, 2 * R, 2 * R, b64(img)),
            '<radialGradient id="dome" cx="0.4" cy="0.35" r="0.75"><stop offset="0" stop-color="#fff" stop-opacity="0.10"/>'
            '<stop offset="1" stop-color="#000" stop-opacity="0.22"/></radialGradient><circle r="%.2f" fill="url(#dome)"/>' % R,
            cord("M%.2f,0 A%.2f,%.2f 0 1,0 %.2f,0 A%.2f,%.2f 0 1,0 %.2f,0" % (R + 0.6, R + 0.6, R + 0.6, -R - 0.6, R + 0.6, R + 0.6, R + 0.6)),
            '<text x="0" y="%.1f" font-family="Lato" font-size="6" fill="#666" text-anchor="middle">перед ↓</text>' % (R + m - 6)]
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%g %g %g %g">'
           '<defs><filter id="blur" x="-30%%" y="-30%%" width="160%%" height="160%%"><feGaussianBlur stdDeviation="4"/></filter></defs>%s</svg>'
           % (2 * (R + m) * px, 2 * (R + m) * px, -R - m, -R - m, 2 * (R + m), 2 * (R + m), "".join(body)))
    p = os.path.join(ROOT, "build", "top_view.svg")
    open(p, "w").write(svg)
    subprocess.run(["rsvg-convert", p, "-o", out_png], check=True)


def closeups(size, out_dir):
    # wordmark: front-on, low camera, high resolution
    three_quarter(size, os.path.join(out_dir, "closeup-wordmark.png"), elev=10.0, yaw=0.0, px=16.0, with_head=False,
                  view=(-64, -52, 128, 76))
    # Kubernetes: flat top crop at high resolution
    c, R = art.crown_svg(size)
    p = os.path.join(out_dir, "closeup-kubernetes.png")
    art.render_png(art.doc(90, 90, c, px=18, vb=(-45, -45, 90, 90)), p)
    os.replace(p[:-4] + ".svg", os.path.join(ROOT, "build", "closeup-kubernetes.svg"))


def build_all(size=D.BASE_SIZE):
    out = os.path.join(ROOT, "mockups")
    os.makedirs(out, exist_ok=True)
    art.textures(size, px=TEX_PX)
    three_quarter(size, os.path.join(out, "tiubeteika-3q-front.png"))
    three_quarter(size, os.path.join(out, "tiubeteika-3q-front-left.png"), yaw=-30.0)
    three_quarter(size, os.path.join(out, "tiubeteika-3q-back.png"), yaw=150.0)
    top_view(size, os.path.join(out, "tiubeteika-top.png"))
    closeups(size, out)


if __name__ == "__main__":
    build_all()

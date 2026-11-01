import os
import math
from PIL import Image, ImageDraw

def draw_leaf_icon(size=512, is_maskable=False, is_foreground_only=False):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 1. Background
    if not is_foreground_only:
        corner_radius = size // 5 if not is_maskable else 0
        bg_bbox = [0, 0, size, size]
        if corner_radius > 0:
            draw.rounded_rectangle(bg_bbox, radius=corner_radius, fill=(6, 78, 59, 255))
        else:
            draw.rectangle(bg_bbox, fill=(6, 78, 59, 255))

    # Leaf coordinates scaled to size
    # Safe area padding: if maskable or foreground, leave 20% margin
    scale = size / 512.0
    if is_foreground_only or is_maskable:
        # Scale down slightly to fit safe area
        leaf_scale = scale * 0.75
        offset_x = size * 0.125
        offset_y = size * 0.125
    else:
        leaf_scale = scale * 0.85
        offset_x = size * 0.08
        offset_y = size * 0.08

    def pt(x, y):
        return (x * leaf_scale + offset_x, y * leaf_scale + offset_y)

    # Draw Leaf Body (Polygon approximation of bezier curve)
    # Leaf apex at (410, 100), base at (176, 405)
    leaf_poly = [
        pt(410, 102),
        pt(360, 110),
        pt(300, 130),
        pt(240, 160),
        pt(190, 200),
        pt(150, 250),
        pt(135, 310),
        pt(140, 360),
        pt(176, 405),
        pt(220, 420),
        pt(270, 415),
        pt(320, 395),
        pt(360, 360),
        pt(395, 305),
        pt(415, 240),
        pt(420, 170),
        pt(415, 120),
    ]
    # Draw vibrant emerald leaf fill
    draw.polygon(leaf_poly, fill=(52, 211, 153, 255))  # Emerald 400

    # Draw Central Main Vein
    vein_width = max(2, int(12 * leaf_scale))
    vein_points = [
        pt(410, 102),
        pt(350, 200),
        pt(280, 280),
        pt(210, 350),
        pt(140, 420)
    ]
    draw.line(vein_points, fill=(6, 78, 59, 255), width=vein_width, joint="curve")

    # Side Veins
    sub_width = max(1, int(8 * leaf_scale))
    side_veins = [
        (pt(350, 180), pt(280, 165)),
        (pt(300, 240), pt(220, 225)),
        (pt(250, 300), pt(175, 290)),
        (pt(355, 205), pt(350, 260)),
        (pt(305, 265), pt(295, 320)),
    ]
    for start, end in side_veins:
        draw.line([start, end], fill=(6, 78, 59, 255), width=sub_width)

    # Morning Dew Droplet Highlight
    drop_x, drop_y = pt(220, 210)
    drop_r = max(2, int(14 * leaf_scale))
    draw.ellipse([drop_x - drop_r, drop_y - drop_r, drop_x + drop_r, drop_y + drop_r], fill=(255, 255, 255, 230))

    return img

def main():
    root = r"c:\Users\N TECH\Downloads\CROP SATHI"
    
    # 1. PWA Icons
    pwa_dir = os.path.join(root, "frontend", "public", "icons")
    os.makedirs(pwa_dir, exist_ok=True)
    
    img_192 = draw_leaf_icon(192)
    img_192.save(os.path.join(pwa_dir, "icon-192.png"))
    
    img_512 = draw_leaf_icon(512)
    img_512.save(os.path.join(pwa_dir, "icon-512.png"))
    
    img_mask = draw_leaf_icon(512, is_maskable=True)
    img_mask.save(os.path.join(pwa_dir, "icon-maskable-512.png"))
    print("PWA Icons generated successfully.")

    # 2. Android Mipmap Icons
    res_dir = os.path.join(root, "frontend", "android", "app", "src", "main", "res")
    densities = {
        "mipmap-mdpi": (48, 108),
        "mipmap-hdpi": (72, 162),
        "mipmap-xhdpi": (96, 216),
        "mipmap-xxhdpi": (144, 324),
        "mipmap-xxxhdpi": (192, 432),
    }

    for folder, (std_size, fg_size) in densities.items():
        target_dir = os.path.join(res_dir, folder)
        if not os.path.exists(target_dir):
            continue
        
        # Standard launcher icon
        std_img = draw_leaf_icon(std_size)
        std_img.save(os.path.join(target_dir, "ic_launcher.png"))

        # Round launcher icon
        round_img = draw_leaf_icon(std_size, is_maskable=False)
        # Create circular mask for round
        mask = Image.new("L", (std_size, std_size), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.ellipse([0, 0, std_size, std_size], fill=255)
        round_final = Image.new("RGBA", (std_size, std_size), (0, 0, 0, 0))
        round_final.paste(draw_leaf_icon(std_size, is_maskable=True), (0, 0), mask=mask)
        round_final.save(os.path.join(target_dir, "ic_launcher_round.png"))

        # Adaptive Foreground icon
        fg_img = draw_leaf_icon(fg_size, is_foreground_only=True)
        fg_img.save(os.path.join(target_dir, "ic_launcher_foreground.png"))
        print(f"Android {folder} icons updated.")

    print("All leaf icons and Android launcher graphics generated successfully!")

if __name__ == "__main__":
    main()

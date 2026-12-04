from PIL import Image, ImageDraw, ImageFont
import os

def create_icon():
    os.makedirs('assets', exist_ok=True)
    
    size = 512
    image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    
    circle_color = (41, 128, 185)
    draw.ellipse([(0, 0), (size, size)], fill=circle_color)
    
    lock_color = (255, 255, 255)
    lock_width = size * 0.4
    lock_height = size * 0.5
    lock_x = (size - lock_width) / 2
    lock_y = (size - lock_height) / 2
    
    draw.rectangle(
        [(lock_x, lock_y), (lock_x + lock_width, lock_y + lock_height)],
        fill=lock_color
    )
    
    arc_width = lock_width * 0.8
    arc_height = lock_height * 0.3
    arc_x = (size - arc_width) / 2
    arc_y = lock_y - arc_height
    draw.arc(
        [(arc_x, arc_y), (arc_x + arc_width, arc_y + arc_height * 2)],
        0, 180, fill=lock_color, width=int(size * 0.05)
    )
    
    image.save('assets/icon.ico', format='ICO', sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])
    print("图标已创建：assets/icon.ico")

if __name__ == '__main__':
    create_icon() 
import pygame as pg
import math
from MAZE_architect import MazeArchitect

# 1. Setup the Map
MAP_SIZE = 11
architect = MazeArchitect(MAP_SIZE)
# 2. Generate the actual array to use
MAP, START_POS, END_POS = architect.generate()
TILE_SIZE = 800 // MAP_SIZE
map_total_width = MAP.shape[1] * TILE_SIZE
map_total_height = MAP.shape[0] * TILE_SIZE
DISCOVERY_MAP = [[False for _ in range(MAP.shape[1])] for _ in range(MAP.shape[0])]

# 初始化 pygame
pg.init()

# 自動計算視窗大小 (左 800 畫 2D，右 800 畫 3D)
SCREEN_WIDTH = 1600
SCREEN_HEIGHT = 800
SCREEN_3D_OFFSET = 800  # 3D 畫面起點
SCREEN_3D_WIDTH = 800   # 3D 畫面寬度
OFFSET_X = (SCREEN_3D_OFFSET - map_total_width) // 2
OFFSET_Y = (SCREEN_HEIGHT - map_total_height) // 2
MAX_WALL_BRIGHTNESS = 240
RES = 4 
screen = pg.display.set_mode(
    (SCREEN_WIDTH, SCREEN_HEIGHT), 
    pg.HWSURFACE | pg.DOUBLEBUF, 
    vsync=1
)
clock = pg.time.Clock()

class Player:
    def __init__(self, x, y, angle):
        self.x = x
        self.y = y
        self.angle = angle
        self.radius = TILE_SIZE * 0.3
        self.fov = math.radians(60)
        self.half_fov = self.fov / 2

        # 200 條射線完美兼顧 3D 密度與效能
        self.num_rays = int(SCREEN_3D_WIDTH * RES)
        self.plane_length = math.tan(self.half_fov)
        
        # 視距公式
        self.dv = (SCREEN_3D_WIDTH / 2) / self.plane_length
        
    def move(self, dx, dy):
        """絲滑滑牆移動"""
        if not self.collision_check(self.x + dx, self.y):
            self.x += dx
        if not self.collision_check(self.x, self.y + dy):
            self.y += dy

    def rotate(self, d_angle):
        self.angle = (self.angle + d_angle) % (2 * math.pi)

    def collision_check(self, x, y):
        for offset_x in [-self.radius, self.radius]:
            for offset_y in [-self.radius, self.radius]:
                check_x = int((x + offset_x) // TILE_SIZE)
                check_y = int((y + offset_y) // TILE_SIZE)
                if not (0 <= check_x < MAP.shape[1] and 0 <= check_y < MAP.shape[0]):
                    return True
                if MAP[check_y][check_x] == 1:
                    return True
        return False
        
    def render_2d_and_3d(self, surface):
        
        # 🌟 核心改進：根據發射總數計算每條牆壁矩形的【精確浮點數像素寬度】
        line_width = SCREEN_3D_WIDTH / self.num_rays
        
        ray_endpoints = []

        # ─── 核心發射與直出繪製迴圈（自動適應 RES 密度） ───
        for i in range(self.num_rays):
            # 🌟 終極抗魚眼數學核心：
            # 計算目前這條射線在螢幕 X 軸上的相對位置 (-1.0 到 1.0)
            screen_x = 2 * i / max(1, self.num_rays - 1) - 1.0
            
            # 利用正切函數的逆運算（arctan），計算出平面均勻步進對應的射線夾角
            ray_angle = self.angle + math.atan(screen_x * self.plane_length)
            
            cos_a = math.cos(ray_angle)
            sin_a = math.sin(ray_angle)
            
            # DDA 演算法起始點
            mx = int(self.x // TILE_SIZE)
            my = int(self.y // TILE_SIZE)
            
            delta_dist_x = abs(1 / cos_a) if cos_a != 0 else 1e30
            delta_dist_y = abs(1 / sin_a) if sin_a != 0 else 1e30
            
            if cos_a < 0:
                side_dist_x = (self.x / TILE_SIZE - mx) * delta_dist_x
                step_x = -1
            else:
                side_dist_x = (mx + 1.0 - self.x / TILE_SIZE) * delta_dist_x
                step_x = 1
                
            if sin_a < 0:
                side_dist_y = (self.y / TILE_SIZE - my) * delta_dist_y
                step_y = -1
            else:
                side_dist_y = (my + 1.0 - self.y / TILE_SIZE) * delta_dist_y
                step_y = 1
            
            distance = 0
            while True:
                
                if side_dist_x < side_dist_y:
                    distance = side_dist_x
                    side_dist_x += delta_dist_x
                    mx += step_x
                else:
                    distance = side_dist_y
                    side_dist_y += delta_dist_y
                    my += step_y

                if 0 <= mx < MAP.shape[1] and 0 <= my < MAP.shape[0]:
                    DISCOVERY_MAP[my][mx] = True
                if not (0 <= mx < MAP.shape[1] and 0 <= my < MAP.shape[0]):
                    break
                if MAP[my][mx] == 1:
                    break
            
            distance *= TILE_SIZE
            
            # 儲存 2D 終點
            ray_x = self.x + cos_a * distance
            ray_y = self.y + sin_a * distance
            ray_endpoints.append((int(ray_x), int(ray_y)))

            # ─── 3D 透視投影 ───
            corrected_dist = distance * math.cos(ray_angle - self.angle)
            if corrected_dist == 0: 
                corrected_dist = 0.0001 
            
            final_height = int((TILE_SIZE * self.dv) / corrected_dist)
            
            # 陰影計算
            dist_in_tiles = distance / TILE_SIZE
            shade = MAX_WALL_BRIGHTNESS / (1 + dist_in_tiles ** 2 * 0.05)
            final_shade = max(0, min(255, int(shade)))
            wall_color = (final_shade, final_shade, final_shade)
            
            # 🌟 核心改進：X 座標以浮點數連續步進，寬度使用 math.ceil 進位
            # 這能保證當 RES = 0.5 時，寬度會擴大為 2 像素；當 RES = 1 時為 1 像素，且永不留縫隙
            screen_3d_x = SCREEN_3D_OFFSET + (i * line_width)
            y_start = (SCREEN_HEIGHT // 2) - (final_height // 2)
            
            pg.draw.rect(surface, wall_color, (int(screen_3d_x), y_start, math.ceil(line_width), final_height))
            
        # ─── 🌟 效能優化：2D 射線批量步進抽樣繪製 ───
        # 當 RES 很高時，透過 [::step] 語法每隔幾條射線才畫一條，徹底解放 CPU 壓力！
        # 這樣一來，不論 RES 開到多高，2D 繪圖呼叫永遠被限制在流暢的 100-200 次以內
        step = max(1, int(RES)) 
        for end_x, end_y in ray_endpoints[::step]:
            pg.draw.line(surface, (0, 140, 0), (int(self.x + OFFSET_X), int(self.y + OFFSET_Y)), (end_x + OFFSET_X, end_y + OFFSET_Y), 1)
    
    def render_3d_ground_tiles(self, surface):
        targets = [(START_POS, (0, 200, 80)), (END_POS, (200, 40, 40))]

        # Calculate the exact slope of the FOV edges in Camera Space
        # This matches your 'plane_length' used in the raycasting DDA
        fov_slope = self.plane_length 

        for pos, color in targets:
            grid_x, grid_y = pos
            world_corners = [
                (grid_x * TILE_SIZE - 0.5, grid_y * TILE_SIZE - 0.5),
                ((grid_x + 1) * TILE_SIZE + 0.5, grid_y * TILE_SIZE - 0.5),
                ((grid_x + 1) * TILE_SIZE + 0.5, (grid_y + 1) * TILE_SIZE + 0.5),
                (grid_x * TILE_SIZE - 0.5, (grid_y + 1) * TILE_SIZE + 0.5)
            ]

            # 1. World to Camera Space
            cam_points = []
            cos_a = math.cos(-self.angle)
            sin_a = math.sin(-self.angle)
            for cx, cy in world_corners:
                dx, dy = cx - self.x, cy - self.y
                cam_points.append({
                    'x': dx * cos_a - dy * sin_a, 
                    'y': dx * sin_a + dy * cos_a
                })

            # 2. Clipping Logic (Sutherland-Hodgman)
            def clip_polygon(pts, inside_func):
                new_pts = []
                for i in range(len(pts)):
                    p1, p2 = pts[i], pts[(i + 1) % len(pts)]
                    in1, in2 = inside_func(p1), inside_func(p2)
                    if in1 and in2: new_pts.append(p2)
                    elif in1: new_pts.append(intersect(p1, p2, inside_func))
                    elif in2:
                        new_pts.append(intersect(p1, p2, inside_func))
                        new_pts.append(p2)
                return new_pts

            def intersect(p1, p2, inside_func):
                # Binary search for the edge (most stable for slope clipping)
                low, high = 0.0, 1.0
                for _ in range(10):
                    mid = (low + high) / 2
                    test_p = {'x': p1['x'] + mid*(p2['x']-p1['x']), 'y': p1['y'] + mid*(p2['y']-p1['y'])}
                    if inside_func(test_p) == inside_func(p1): low = mid
                    else: high = mid
                return {'x': p1['x'] + low*(p2['x']-p1['x']), 'y': p1['y'] + low*(p2['y']-p1['y'])}

            # --- Apply The Three 3D Clipping Planes ---
            # Plane 1: Near plane (x > 0.1)
            clipped = clip_polygon(cam_points, lambda p: p['x'] > 0.1)
            # Plane 2: Right FOV edge
            clipped = clip_polygon(clipped, lambda p: p['y'] / p['x'] < fov_slope)
            # Plane 3: Left FOV edge
            clipped = clip_polygon(clipped, lambda p: p['y'] / p['x'] > -fov_slope)

            # 3. Final Screen Projection
            final_pixels = []
            avg_dist_x = 0
            
            for p in clipped:
                # Keep track of distance for shading calculation
                avg_dist_x += p['x']
                
                screen_x = (p['y'] / p['x']) * self.dv + (SCREEN_3D_WIDTH // 2)
                screen_y = ((TILE_SIZE / 2) / p['x']) * self.dv + (SCREEN_HEIGHT // 2)
                final_pixels.append((SCREEN_3D_OFFSET + screen_x, screen_y))

            if len(final_pixels) >= 3:
                # 1. Calculate Shade Factor based on distance (in tiles)
                # We use the average X distance of the clipped points
                avg_dist_tiles = (avg_dist_x / len(clipped)) / TILE_SIZE
                
                # 2. Use the same Quadratic Falloff as your walls
                # Higher number = darker shadows
                shade_factor = 1 / (1 + (avg_dist_tiles ** 2) * 0.05)
                
                # 3. Apply shade to the base color
                shadowed_color = (
                    int(color[0] * shade_factor),
                    int(color[1] * shade_factor),
                    int(color[2] * shade_factor)
                )
                
                pg.draw.polygon(surface, shadowed_color, final_pixels)

    
    def draw_sky_and_floor(self, surface):
        SKY_COLOR = (50, 70, 90)     
        FLOOR_COLOR = (30, 30, 30)
    
        # 1. First, draw the solid background bases
        pg.draw.rect(surface, SKY_COLOR, (SCREEN_3D_OFFSET, 0, SCREEN_3D_WIDTH, SCREEN_HEIGHT // 2))
        pg.draw.rect(surface, FLOOR_COLOR, (SCREEN_3D_OFFSET, SCREEN_HEIGHT // 2, SCREEN_3D_WIDTH, SCREEN_HEIGHT // 2))

        # 2. Then, layer the shadow gradient ON TOP
        # We create a temporary surface for the whole floor shadow to save CPU
        shadow_overlay = pg.Surface((SCREEN_3D_WIDTH, SCREEN_HEIGHT // 2), pg.SRCALPHA)
    
        for i in range(0, SCREEN_HEIGHT // 2, 4):
            # Inverse alpha: Darker at the horizon (top), transparent at the feet (bottom)
            # Horizon is at i=0, Feet are at i=SCREEN_HEIGHT//2
            alpha = int(255 * (1 - (i / (SCREEN_HEIGHT // 2))))
        
            # Draw shadow strips onto the overlay
            pg.draw.rect(shadow_overlay, (0, 0, 0, alpha), (0, i, SCREEN_3D_WIDTH, 4))
    
        # 3. Blit the shadow overlay once
        surface.blit(shadow_overlay, (SCREEN_3D_OFFSET, SCREEN_HEIGHT // 2))


# ─── 初始化玩家 ───
start_px = architect.start[0] * TILE_SIZE + TILE_SIZE // 2
start_py = architect.start[1] * TILE_SIZE + TILE_SIZE // 2
p = Player(start_px, start_py, 0.0)

running = True
while running:
    # 鎖定 60 幀，並計算精確的 dt（秒）
    dt = clock.tick() / 1000.0
    TILES_PER_SECOND = 150.0
    MOVE_SPEED = (TILE_SIZE * TILES_PER_SECOND) / 60 * dt        
    rot_speed = 3.0 * dt          

    for event in pg.event.get():
        if event.type == pg.QUIT:
            running = False
        if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE:
            running = False

    keys = pg.key.get_pressed()
    
    # 旋轉視角
    if keys[pg.K_LEFT]:  p.rotate(-rot_speed)
    if keys[pg.K_RIGHT]: p.rotate(rot_speed)
        
    # 前後左右四向絲滑移動量計算
    dx, dy = 0.0, 0.0
    if keys[pg.K_w] or keys[pg.K_UP]:
        dx += math.cos(p.angle) * MOVE_SPEED
        dy += math.sin(p.angle) * MOVE_SPEED
    if keys[pg.K_s] or keys[pg.K_DOWN]:
        dx -= math.cos(p.angle) * MOVE_SPEED
        dy -= math.sin(p.angle) * MOVE_SPEED
    if keys[pg.K_a]:
        dx += math.cos(p.angle - math.pi / 2) * MOVE_SPEED
        dy += math.sin(p.angle - math.pi / 2) * MOVE_SPEED
    if keys[pg.K_d]:
        dx += math.cos(p.angle + math.pi / 2) * MOVE_SPEED
        dy += math.sin(p.angle + math.pi / 2) * MOVE_SPEED

    # 執行絲滑滑牆碰撞判定
    p.move(dx, dy)

    # 3. ─── 畫面物理分層渲染（核心優化順序） ───
    # A. 基礎背景清空
    screen.fill((20, 20, 20))
    
    # B. 先渲染右半邊 3D 視窗的遠景（天空與地面）
    p.draw_sky_and_floor(screen)

    p.render_3d_ground_tiles(screen)
    
    # C. 再渲染左半邊 2D 地圖的網格
    # 💡 優化：將純白牆面降級為有質感的暗灰色 (80, 80, 80)，讓視覺焦點留在 3D 畫面上
    for row_idx, row in enumerate(MAP):
        for col_idx, cell in enumerate(row):
            # Apply the centralizing offsets here:
            x = (col_idx * TILE_SIZE) + OFFSET_X
            y = (row_idx * TILE_SIZE) + OFFSET_Y
        
            # Determine color (your existing logic)
            if (col_idx, row_idx) == START_POS:
                grid_color = (0, 255, 0)
            elif (col_idx, row_idx) == END_POS:
                grid_color = (255, 0, 0)
            elif cell == 1:
                grid_color = (255, 255, 255)
            else:
                grid_color = (40, 40, 40)

            # Draw the rectangle with the new centered (x, y)
            pg.draw.rect(screen, grid_color, (x, y, TILE_SIZE - 2, TILE_SIZE - 2))

    # D. 發射高密度 DDA 射線，同時輸出 3D 像素牆面 與 2D 抽樣掃描線
    p.render_2d_and_3d(screen)

    # E. 最後在 2D 小地圖上堆疊繪製「玩家本體黃色三角形」
    # Constants for the triangle shape (in radians)
    # 0.5 is roughly 30 degrees, making a nice sharp point
    REAR_ANGLE = 2.6  
    PLAYER_ICON_SIZE = TILE_SIZE * 0.4 # Scale icon to fit the tile size

    # Calculate the three points of the triangle
    # 1. The Tip (Forward)
    point_front = (int(p.x + math.cos(p.angle) * PLAYER_ICON_SIZE + OFFSET_X),
                   int(p.y + math.sin(p.angle) * PLAYER_ICON_SIZE + OFFSET_Y))

    # 2. Back Left
    point_left = (int(p.x + math.cos(p.angle + REAR_ANGLE) * PLAYER_ICON_SIZE + OFFSET_X),
                  int(p.y + math.sin(p.angle + REAR_ANGLE) * PLAYER_ICON_SIZE + OFFSET_Y))

    # 3. Back Right
    point_right = (int(p.x + math.cos(p.angle - REAR_ANGLE) * PLAYER_ICON_SIZE + OFFSET_X),
                   int(p.y + math.sin(p.angle - REAR_ANGLE) * PLAYER_ICON_SIZE + OFFSET_Y))

    # Draw the triangle
    pg.draw.polygon(screen, (255, 255, 0), [point_front, point_left, point_right])

    # 4. 刷新螢幕與效能資訊即時監控
    pg.display.flip()
    pg.display.set_caption(f"Raycasting Engine 3D | FPS: {clock.get_fps():.2f} | RES: {RES}")

pg.quit()

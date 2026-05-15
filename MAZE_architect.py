import pygame as pg
import numpy as np
import random

# --- CONFIGURATION ---
MAP_SIZE = 101  # Keep it odd for the algorithm
SCREEN_RES = 800 
# Calculate tile size to fit perfectly within 800px
TILE_SIZE = SCREEN_RES // MAP_SIZE
# Calculate offset to center the maze if there's leftover space
OFFSET = (SCREEN_RES - (MAP_SIZE * TILE_SIZE)) // 2

class MazeArchitect:
    def __init__(self, size):
        self.size = size
        self.grid = np.ones((self.size, self.size), dtype=int)
        self.start = (1, 1)
        self.end = (self.size - 2, self.size - 2)

    def generate(self):
        self.grid.fill(1)
        stack = [self.start]
        self.grid[self.start[1], self.start[0]] = 0
        visited = {self.start}

        while stack:
            cx, cy = stack[-1]
            neighbors = []
            for dx, dy in [(0, -2), (0, 2), (-2, 0), (2, 0)]:
                nx, ny = cx + dx, cy + dy
                if 1 <= nx < self.size - 1 and 1 <= ny < self.size - 1:
                    if (nx, ny) not in visited:
                        neighbors.append((nx, ny))

            if neighbors:
                nx, ny = random.choice(neighbors)
                # Remove wall between
                self.grid[cy + (ny - cy) // 2, cx + (nx - cx) // 2] = 0
                self.grid[ny, nx] = 0
                visited.add((nx, ny))
                stack.append((nx, ny))
            else:
                stack.pop()

        # Place End Point in the last walkable quadrant
        walkable = np.argwhere(self.grid == 0)
        far_tiles = [tuple(p[::-1]) for p in walkable if p[0] > self.size*0.7 and p[1] > self.size*0.7]
        if far_tiles:
            self.end = random.choice(far_tiles)
        
        return self.grid, self.start, self.end

# --- DRAWING ---
if __name__ == "__main__":
    # This code ONLY runs when you play this file directly
    pg.init()
    SCREEN_RES = 800
    screen = pg.display.set_mode((SCREEN_RES, SCREEN_RES))
    architect = MazeArchitect(MAP_SIZE)
    maze_data, start_node, end_node = architect.generate()

    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                pg.quit()
                exit()
            if event.type == pg.KEYDOWN and event.key == pg.K_SPACE:
                maze_data = architect.generate()

        # Dark background like your image
        screen.fill((25, 25, 30))
    
        for y in range(MAP_SIZE):
            for x in range(MAP_SIZE):
                # Coordinates with centering offset
                draw_x = OFFSET + x * TILE_SIZE
                draw_y = OFFSET + y * TILE_SIZE
            
                # Draw Walls (The dark grey lines in your image)
                if maze_data[y, x] == 1:
                    pg.draw.rect(screen, (45, 45, 55), (draw_x, draw_y, TILE_SIZE, TILE_SIZE))
            
                # Start (Green)
                if (x, y) == start_node:
                    pg.draw.rect(screen, (0, 255, 100), (draw_x, draw_y, TILE_SIZE, TILE_SIZE))
            
                # End (Red)
                elif (x, y) == end_node:
                    pg.draw.rect(screen, (255, 50, 50), (draw_x, draw_y, TILE_SIZE, TILE_SIZE))

        pg.display.flip()
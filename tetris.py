import pygame
import random
from enum import Enum

# 초기화
pygame.init()

# 상수
SCREEN_WIDTH = 300
SCREEN_HEIGHT = 600
GRID_WIDTH = 10
GRID_HEIGHT = 20
BLOCK_SIZE = 30
NEXT_BOX_WIDTH = 120
NEXT_BOX_HEIGHT = 120

# 색상
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
LIGHT_GRAY = (200, 200, 200)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
PURPLE = (128, 0, 128)
CYAN = (0, 255, 255)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)

# 테트로미노 모양
TETROMINOES = {
    'I': {
        'shape': [[1, 1, 1, 1]],
        'color': CYAN
    },
    'O': {
        'shape': [[1, 1], [1, 1]],
        'color': YELLOW
    },
    'T': {
        'shape': [[0, 1, 0], [1, 1, 1]],
        'color': PURPLE
    },
    'S': {
        'shape': [[0, 1, 1], [1, 1, 0]],
        'color': GREEN
    },
    'Z': {
        'shape': [[1, 1, 0], [0, 1, 1]],
        'color': RED
    },
    'J': {
        'shape': [[1, 0, 0], [1, 1, 1]],
        'color': BLUE
    },
    'L': {
        'shape': [[0, 0, 1], [1, 1, 1]],
        'color': ORANGE
    }
}

class Tetris:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH + NEXT_BOX_WIDTH + 20, SCREEN_HEIGHT))
        pygame.display.set_caption("Tetris")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        
        self.grid = [[0 for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
        self.score = 0
        self.level = 1
        self.fall_speed = 500  # milliseconds
        self.last_fall_time = pygame.time.get_ticks()
        
        self.current_piece = self.create_new_piece()
        self.next_piece = self.create_new_piece()
        self.game_over = False
        
    def create_new_piece(self):
        piece_type = random.choice(list(TETROMINOES.keys()))
        piece = {
            'type': piece_type,
            'shape': [row[:] for row in TETROMINOES[piece_type]['shape']],
            'color': TETROMINOES[piece_type]['color'],
            'x': GRID_WIDTH // 2 - len(TETROMINOES[piece_type]['shape'][0]) // 2,
            'y': 0
        }
        return piece
    
    def rotate_piece(self, piece):
        # 시계 방향 90도 회전
        rows = len(piece['shape'])
        cols = len(piece['shape'][0])
        rotated = [[0 for _ in range(rows)] for _ in range(cols)]
        
        for r in range(rows):
            for c in range(cols):
                rotated[c][rows - 1 - r] = piece['shape'][r][c]
        
        return rotated
    
    def can_move(self, piece, dx, dy):
        new_x = piece['x'] + dx
        new_y = piece['y'] + dy
        
        for r, row in enumerate(piece['shape']):
            for c, cell in enumerate(row):
                if cell:
                    grid_x = new_x + c
                    grid_y = new_y + r
                    
                    if grid_x < 0 or grid_x >= GRID_WIDTH or grid_y >= GRID_HEIGHT:
                        return False
                    
                    if grid_y >= 0 and self.grid[grid_y][grid_x]:
                        return False
        
        return True
    
    def place_piece(self, piece):
        for r, row in enumerate(piece['shape']):
            for c, cell in enumerate(row):
                if cell:
                    grid_x = piece['x'] + c
                    grid_y = piece['y'] + r
                    
                    if grid_y >= 0:
                        self.grid[grid_y][grid_x] = piece['color']
    
    def clear_lines(self):
        lines_cleared = 0
        new_grid = []
        
        for row in self.grid:
            if all(cell for cell in row):
                lines_cleared += 1
            else:
                new_grid.append(row)
        
        for _ in range(lines_cleared):
            new_grid.insert(0, [0 for _ in range(GRID_WIDTH)])
        
        self.grid = new_grid
        
        if lines_cleared:
            self.score += lines_cleared ** 2 * 100
            self.level = 1 + self.score // 1000
            self.fall_speed = max(100, 500 - self.level * 20)
        
        return lines_cleared
    
    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_LEFT:
                    if self.can_move(self.current_piece, -1, 0):
                        self.current_piece['x'] -= 1
                
                elif event.key == pygame.K_RIGHT:
                    if self.can_move(self.current_piece, 1, 0):
                        self.current_piece['x'] += 1
                
                elif event.key == pygame.K_DOWN:
                    if self.can_move(self.current_piece, 0, 1):
                        self.current_piece['y'] += 1
                
                elif event.key == pygame.K_UP:
                    rotated_shape = self.rotate_piece(self.current_piece)
                    original_shape = self.current_piece['shape']
                    self.current_piece['shape'] = rotated_shape
                    
                    if not self.can_move(self.current_piece, 0, 0):
                        self.current_piece['shape'] = original_shape
                
                elif event.key == pygame.K_SPACE:
                    while self.can_move(self.current_piece, 0, 1):
                        self.current_piece['y'] += 1
        
        return True
    
    def update(self):
        current_time = pygame.time.get_ticks()
        
        if current_time - self.last_fall_time >= self.fall_speed:
            if self.can_move(self.current_piece, 0, 1):
                self.current_piece['y'] += 1
            else:
                self.place_piece(self.current_piece)
                self.clear_lines()
                self.current_piece = self.next_piece
                self.next_piece = self.create_new_piece()
                
                if not self.can_move(self.current_piece, 0, 0):
                    self.game_over = True
            
            self.last_fall_time = current_time
    
    def draw(self):
        self.screen.fill(BLACK)
        
        # 게임 보드 배경
        pygame.draw.rect(self.screen, GRAY, (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))
        
        # 그리드 선 그리기
        for x in range(GRID_WIDTH + 1):
            pygame.draw.line(self.screen, LIGHT_GRAY, 
                            (x * BLOCK_SIZE, 0), 
                            (x * BLOCK_SIZE, SCREEN_HEIGHT))
        
        for y in range(GRID_HEIGHT + 1):
            pygame.draw.line(self.screen, LIGHT_GRAY, 
                            (0, y * BLOCK_SIZE), 
                            (SCREEN_WIDTH, y * BLOCK_SIZE))
        
        # 보드에 놓여진 블록 그리기
        for y in range(GRID_HEIGHT):
            for x in range(GRID_WIDTH):
                if self.grid[y][x]:
                    pygame.draw.rect(self.screen, self.grid[y][x], 
                                    (x * BLOCK_SIZE, y * BLOCK_SIZE, 
                                     BLOCK_SIZE, BLOCK_SIZE))
                    pygame.draw.rect(self.screen, BLACK, 
                                    (x * BLOCK_SIZE, y * BLOCK_SIZE, 
                                     BLOCK_SIZE, BLOCK_SIZE), 1)
        
        # 현재 피스 그리기
        for r, row in enumerate(self.current_piece['shape']):
            for c, cell in enumerate(row):
                if cell:
                    x = (self.current_piece['x'] + c) * BLOCK_SIZE
                    y = (self.current_piece['y'] + r) * BLOCK_SIZE
                    pygame.draw.rect(self.screen, self.current_piece['color'], 
                                    (x, y, BLOCK_SIZE, BLOCK_SIZE))
                    pygame.draw.rect(self.screen, BLACK, 
                                    (x, y, BLOCK_SIZE, BLOCK_SIZE), 1)
        
        # 우측 패널
        panel_x = SCREEN_WIDTH + 10
        
        # 다음 피스 박스
        pygame.draw.rect(self.screen, WHITE, (panel_x, 10, NEXT_BOX_WIDTH, NEXT_BOX_HEIGHT), 2)
        next_text = self.small_font.render("NEXT", True, WHITE)
        self.screen.blit(next_text, (panel_x + 25, 15))
        
        # 다음 피스 그리기
        for r, row in enumerate(self.next_piece['shape']):
            for c, cell in enumerate(row):
                if cell:
                    x = panel_x + 20 + c * 20
                    y = 50 + r * 20
                    pygame.draw.rect(self.screen, self.next_piece['color'], (x, y, 20, 20))
                    pygame.draw.rect(self.screen, BLACK, (x, y, 20, 20), 1)
        
        # 점수 표시
        score_y = NEXT_BOX_HEIGHT + 40
        score_text = self.font.render(f"Score:", True, WHITE)
        self.screen.blit(score_text, (panel_x, score_y))
        
        score_value = self.font.render(str(self.score), True, YELLOW)
        self.screen.blit(score_value, (panel_x, score_y + 40))
        
        # 레벨 표시
        level_y = score_y + 100
        level_text = self.small_font.render(f"Level: {self.level}", True, WHITE)
        self.screen.blit(level_text, (panel_x, level_y))
        
        # 게임 오버 메시지
        if self.game_over:
            game_over_font = pygame.font.Font(None, 60)
            game_over_text = game_over_font.render("GAME OVER", True, RED)
            text_rect = game_over_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            
            # 반투명 배경
            semi_transparent = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            semi_transparent.set_alpha(200)
            semi_transparent.fill(BLACK)
            self.screen.blit(semi_transparent, (0, 0))
            
            self.screen.blit(game_over_text, text_rect)
        
        pygame.display.flip()
    
    def run(self):
        running = True
        while running:
            running = self.handle_input()
            
            if not self.game_over:
                self.update()
            
            self.draw()
            self.clock.tick(60)
        
        pygame.quit()

if __name__ == "__main__":
    game = Tetris()
    game.run()

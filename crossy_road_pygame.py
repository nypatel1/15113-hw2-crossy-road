import pygame
import random
import math

# Initialize Pygame
pygame.init()

# Game constants
CELL_SIZE = 40
GRID_WIDTH = 11
GRID_HEIGHT = 15
CAMERA_OFFSET = 6  # Player stays at this row from bottom
WIDTH = 440
HEIGHT = 600
FPS = 60

# Colors matching Crossy Road's vibrant aesthetic
COLORS = {
    'grass': (106, 190, 48),
    'grass_dark': (88, 164, 40),
    'road': (60, 60, 60),
    'road_line': (255, 255, 255),
    'water': (51, 153, 255),
    'water_dark': (41, 133, 225),
    'player': (255, 200, 50),
    'player_beak': (255, 140, 0),
    'car_red': (220, 50, 50),
    'car_blue': (50, 100, 220),
    'car_yellow': (255, 220, 50),
    'car_green': (50, 200, 100),
    'log': (139, 90, 43),
    'log_dark': (101, 67, 33),
    'tree': (34, 139, 34),
    'tree_dark': (25, 100, 25),
    'sky': (135, 206, 235),
    'black': (0, 0, 0),
    'white': (255, 255, 255),
}

class Lane:
    def __init__(self, row, laneType):
        self.row = row
        self.type = laneType  # 'grass', 'road', 'water'
        self.obstacles = []
        self.speed = 0
        self.direction = 1  # 1 for right, -1 for left
        
        if laneType == 'road':
            self.speed = random.choice([1.5, 2, 2.5, 3])
            self.direction = random.choice([1, -1])
            self.spawnCars()
        elif laneType == 'water':
            self.speed = random.choice([1, 1.5, 2])
            self.direction = random.choice([1, -1])
            self.spawnLogs()
        elif laneType == 'grass':
            # Randomly add trees
            if random.random() < 0.3:
                numTrees = random.randint(1, 3)
                for _ in range(numTrees):
                    col = random.randint(0, GRID_WIDTH - 1)
                    self.obstacles.append({'type': 'tree', 'col': col})
    
    def spawnCars(self):
        # Spawn 1-3 cars in the lane
        numCars = random.randint(1, 3)
        spacing = GRID_WIDTH / numCars
        for i in range(numCars):
            col = i * spacing + random.uniform(-spacing/3, spacing/3)
            carType = random.choice(['car_red', 'car_blue', 'car_yellow', 'car_green'])
            self.obstacles.append({
                'type': 'car',
                'col': col,
                'color': carType,
                'width': random.choice([1.5, 2])
            })
    
    def spawnLogs(self):
        # Spawn 2-4 logs in the lane
        numLogs = random.randint(2, 4)
        spacing = GRID_WIDTH / numLogs
        for i in range(numLogs):
            col = i * spacing + random.uniform(-spacing/4, spacing/4)
            self.obstacles.append({
                'type': 'log',
                'col': col,
                'width': random.uniform(2, 3.5)
            })
    
    def update(self):
        # Move obstacles
        for obs in self.obstacles:
            obs['col'] += self.speed * self.direction * 0.02
            
            # Wrap around
            if self.direction > 0 and obs['col'] > GRID_WIDTH + 2:
                obs['col'] = -2
            elif self.direction < 0 and obs['col'] < -2:
                obs['col'] = GRID_WIDTH + 2

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Crossy Road")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 32)
        self.small_font = pygame.font.Font(None, 24)
        self.large_font = pygame.font.Font(None, 64)
        
        self.reset()
    
    def reset(self):
        self.gameOver = False
        self.score = 0
        
        # Player position (in grid coordinates)
        # Start at the bottom of the screen
        self.playerCol = GRID_WIDTH // 2
        self.playerRow = 0  # Start at world row 0
        self.playerTargetCol = self.playerCol
        self.playerTargetRow = self.playerRow
        self.playerAnimProgress = 1.0  # 1.0 = at target, 0.0 = just started moving
        
        # World scroll offset - tracks how far the world has scrolled
        self.worldRowOffset = 0  # How many rows we've scrolled
        
        # Generate initial lanes
        self.lanes = []
        for i in range(25):  # Generate ahead
            self.lanes.append(self.generateLane(i))
        
        # Animation
        self.hopCooldown = 0
        self.onLog = False
        
        if not hasattr(self, 'highScore'):
            self.highScore = 0
    
    def generateLane(self, row):
        # Generate lane type based on patterns
        # First 3 rows are always grass (safe starting area)
        if row <= 2:
            return Lane(row, 'grass')
        
        # Random terrain generation with some logic
        rand = random.random()
        if rand < 0.35:
            return Lane(row, 'grass')
        elif rand < 0.65:
            return Lane(row, 'road')
        else:
            return Lane(row, 'water')
    
    def handleInput(self, keys):
        if self.gameOver:
            return
        
        if self.playerAnimProgress < 1.0 or self.hopCooldown > 0:
            return  # Still animating
        
        if keys[pygame.K_UP]:
            self.playerTargetRow += 1
            self.playerAnimProgress = 0
            self.hopCooldown = 15
            # Score is based on furthest row reached
            self.score = max(self.score, self.playerRow + 1)
        elif keys[pygame.K_DOWN]:
            # Can move back but not below row 0
            if self.playerRow > 0:
                self.playerTargetRow -= 1
                self.playerAnimProgress = 0
                self.hopCooldown = 15
        elif keys[pygame.K_LEFT]:
            if self.playerCol > 0:
                self.playerTargetCol -= 1
                self.playerAnimProgress = 0
                self.hopCooldown = 15
        elif keys[pygame.K_RIGHT]:
            if self.playerCol < GRID_WIDTH - 1:
                self.playerTargetCol += 1
                self.playerAnimProgress = 0
                self.hopCooldown = 15
    
    def update(self):
        if self.gameOver:
            return
        
        if self.hopCooldown > 0:
            self.hopCooldown -= 1
        
        # Animate player movement
        if self.playerAnimProgress < 1.0:
            self.playerAnimProgress += 0.15
            if self.playerAnimProgress >= 1.0:
                self.playerAnimProgress = 1.0
                self.playerCol = self.playerTargetCol
                self.playerRow = self.playerTargetRow
        
        # Auto-scroll the world: when player gets past a certain point on screen,
        # scroll the world to keep them near the bottom
        # Player screen position (rows from bottom of screen)
        playerScreenRow = self.playerRow - self.worldRowOffset
        
        # If player is too far up the screen (more than 4 rows from bottom), scroll world
        if playerScreenRow > 4:
            self.worldRowOffset = self.playerRow - 4
        
        # Generate new lanes as we move forward
        maxLaneRow = max(lane.row for lane in self.lanes) if self.lanes else 0
        while maxLaneRow < self.worldRowOffset + 25:
            maxLaneRow += 1
            self.lanes.append(self.generateLane(maxLaneRow))
        
        # Remove old lanes that are off screen
        self.lanes = [lane for lane in self.lanes if lane.row > self.worldRowOffset - 5]
        
        # Update all lanes (move cars and logs)
        for lane in self.lanes:
            lane.update()
        
        # Check collision and log riding
        self.checkCollision()
    
    def checkCollision(self):
        currentLane = None
        for lane in self.lanes:
            if lane.row == self.playerRow:
                currentLane = lane
                break
        
        if currentLane is None:
            return
        
        self.onLog = False
        
        if currentLane.type == 'water':
            # Check if on a log
            onLog = False
            for obs in currentLane.obstacles:
                if obs['type'] == 'log':
                    logLeft = obs['col'] - obs['width'] / 2
                    logRight = obs['col'] + obs['width'] / 2
                    if logLeft <= self.playerCol <= logRight:
                        onLog = True
                        self.onLog = True
                        # Move player with log
                        if self.playerAnimProgress >= 1.0:
                            movement = currentLane.speed * currentLane.direction * 0.02
                            self.playerCol += movement
                            self.playerTargetCol = self.playerCol
                            
                            # Check if pushed off screen
                            if self.playerCol < 0 or self.playerCol >= GRID_WIDTH:
                                self.gameOver = True
                                self.highScore = max(self.highScore, self.score)
                        break
            
            if not onLog and self.playerAnimProgress >= 1.0:
                self.gameOver = True
                self.highScore = max(self.highScore, self.score)
        
        elif currentLane.type == 'road':
            # Check if hit by car
            for obs in currentLane.obstacles:
                if obs['type'] == 'car':
                    carLeft = obs['col'] - obs['width'] / 2
                    carRight = obs['col'] + obs['width'] / 2
                    if carLeft <= self.playerCol <= carRight:
                        self.gameOver = True
                        self.highScore = max(self.highScore, self.score)
                        break
    
    def draw(self):
        # Background
        self.screen.fill(COLORS['sky'])
        
        # Draw lanes
        # Calculate which lanes to draw based on screen position
        for lane in self.lanes:
            # Screen Y position: bottom of screen is row 0
            # Lane's position relative to world offset
            screenRow = lane.row - self.worldRowOffset
            # Convert to pixel position (bottom of screen = high Y value)
            screenY = HEIGHT - (screenRow + 1) * CELL_SIZE
            
            if -CELL_SIZE <= screenY <= HEIGHT:
                self.drawLane(lane, screenY)
        
        # Draw player
        self.drawPlayer()
        
        # Draw UI
        score_text = self.font.render(f'Score: {self.score}', True, COLORS['white'])
        self.screen.blit(score_text, (10, 10))
        
        high_text = self.small_font.render(f'High: {self.highScore}', True, COLORS['white'])
        self.screen.blit(high_text, (10, 40))
        
        if self.gameOver:
            # Game over overlay
            overlay = pygame.Surface((WIDTH, HEIGHT))
            overlay.set_alpha(128)
            overlay.fill(COLORS['black'])
            self.screen.blit(overlay, (0, 0))
            
            game_over_text = self.large_font.render('GAME OVER', True, COLORS['white'])
            text_rect = game_over_text.get_rect(center=(WIDTH/2, HEIGHT/2 - 40))
            self.screen.blit(game_over_text, text_rect)
            
            score_text = self.font.render(f'Score: {self.score}', True, COLORS['white'])
            text_rect = score_text.get_rect(center=(WIDTH/2, HEIGHT/2 + 10))
            self.screen.blit(score_text, text_rect)
            
            restart_text = self.small_font.render("Press 'R' to restart", True, COLORS['white'])
            text_rect = restart_text.get_rect(center=(WIDTH/2, HEIGHT/2 + 50))
            self.screen.blit(restart_text, text_rect)
    
    def drawLane(self, lane, y):
        if lane.type == 'grass':
            # Grass with stripes
            pygame.draw.rect(self.screen, COLORS['grass'], (0, y, WIDTH, CELL_SIZE))
            for i in range(0, WIDTH, CELL_SIZE * 2):
                pygame.draw.rect(self.screen, COLORS['grass_dark'], (i, y, CELL_SIZE, CELL_SIZE))
            
            # Draw trees
            for obs in lane.obstacles:
                if obs['type'] == 'tree':
                    x = obs['col'] * CELL_SIZE
                    self.drawTree(x, y)
        
        elif lane.type == 'road':
            # Road
            pygame.draw.rect(self.screen, COLORS['road'], (0, y, WIDTH, CELL_SIZE))
            # Center dashed line
            for i in range(0, WIDTH, 40):
                pygame.draw.rect(self.screen, COLORS['road_line'], 
                               (i, y + CELL_SIZE//2 - 2, 20, 4))
            
            # Draw cars
            for obs in lane.obstacles:
                if obs['type'] == 'car':
                    x = obs['col'] * CELL_SIZE
                    self.drawCar(x, y, obs['color'], obs['width'] * CELL_SIZE, lane.direction)
        
        elif lane.type == 'water':
            # Water with waves
            pygame.draw.rect(self.screen, COLORS['water'], (0, y, WIDTH, CELL_SIZE))
            for i in range(0, WIDTH, CELL_SIZE):
                if (i // CELL_SIZE + lane.row) % 2 == 0:
                    pygame.draw.rect(self.screen, COLORS['water_dark'], 
                                   (i, y, CELL_SIZE, CELL_SIZE))
            
            # Draw logs
            for obs in lane.obstacles:
                if obs['type'] == 'log':
                    x = obs['col'] * CELL_SIZE
                    self.drawLog(x, y, obs['width'] * CELL_SIZE)
    
    def drawPlayer(self):
        # Interpolate position for smooth movement
        visualCol = self.playerCol
        visualRow = self.playerRow
        
        if self.playerAnimProgress < 1.0:
            t = self.easeOutQuad(self.playerAnimProgress)
            visualCol = self.playerCol + (self.playerTargetCol - self.playerCol) * (1 - t)
            visualRow = self.playerRow + (self.playerTargetRow - self.playerRow) * (1 - t)
        
        x = visualCol * CELL_SIZE + CELL_SIZE / 2
        
        # Calculate Y position: player position relative to world offset, from bottom
        screenRow = visualRow - self.worldRowOffset
        y = HEIGHT - (screenRow + 0.5) * CELL_SIZE
        
        # Hop animation
        hopHeight = 0
        if self.playerAnimProgress < 1.0:
            hopHeight = math.sin(self.playerAnimProgress * math.pi) * 15
        
        y -= hopHeight
        
        # Draw chicken-like character (blocky/voxel style)
        size = CELL_SIZE * 0.7
        
        # Body
        body_rect = pygame.Rect(x - size/2, y - size/2, size, size * 0.8)
        pygame.draw.rect(self.screen, COLORS['player'], body_rect)
        
        # Head (smaller cube on top)
        headSize = size * 0.5
        head_rect = pygame.Rect(x - headSize/2, y - size * 0.6, headSize, headSize)
        pygame.draw.rect(self.screen, COLORS['player'], head_rect)
        
        # Beak
        beakSize = headSize * 0.3
        beak_points = [
            (x + headSize/2, y - size * 0.6),
            (x + headSize/2 + beakSize, y - size * 0.6),
            (x + headSize/2, y - size * 0.5)
        ]
        pygame.draw.polygon(self.screen, COLORS['player_beak'], beak_points)
        
        # Eyes (simple dots)
        eyeSize = 3
        pygame.draw.circle(self.screen, COLORS['black'], 
                         (int(x - headSize * 0.2), int(y - size * 0.65)), eyeSize)
        pygame.draw.circle(self.screen, COLORS['black'], 
                         (int(x + headSize * 0.2), int(y - size * 0.65)), eyeSize)
    
    def drawCar(self, x, y, colorName, width, direction):
        # Blocky car design
        height = CELL_SIZE * 0.6
        y = y + CELL_SIZE/2
        
        # Main body
        car_rect = pygame.Rect(x - width/2, y - height/2, width, height)
        pygame.draw.rect(self.screen, COLORS[colorName], car_rect)
        
        # Darker shade for depth
        darker_color = tuple(max(0, c - 50) for c in COLORS[colorName])
        bottom_rect = pygame.Rect(x - width/2, y, width, height/2)
        pygame.draw.rect(self.screen, darker_color, bottom_rect)
        
        # Windows
        windowColor = (100, 150, 200)
        windowWidth = width * 0.3
        windowHeight = height * 0.4
        offset = width * 0.25 if direction > 0 else -width * 0.25
        window_rect = pygame.Rect(x + offset - windowWidth/2, y - windowHeight/2, 
                                  windowWidth, windowHeight)
        pygame.draw.rect(self.screen, windowColor, window_rect)
    
    def drawLog(self, x, y, width):
        # Floating log
        height = CELL_SIZE * 0.5
        y = y + CELL_SIZE/2
        
        # Main log body
        log_rect = pygame.Rect(x - width/2, y - height/2, width, height)
        pygame.draw.rect(self.screen, COLORS['log'], log_rect)
        
        # Darker stripes for wood texture
        numStripes = int(width / 15)
        for i in range(numStripes):
            stripeX = x - width/2 + i * (width / numStripes)
            stripe_rect = pygame.Rect(stripeX, y - height/2, 3, height)
            pygame.draw.rect(self.screen, COLORS['log_dark'], stripe_rect)
    
    def drawTree(self, x, y):
        # Simple blocky tree
        y = y + CELL_SIZE/2
        
        # Trunk
        trunkWidth = CELL_SIZE * 0.2
        trunkHeight = CELL_SIZE * 0.4
        trunk_rect = pygame.Rect(x - trunkWidth/2, y, trunkWidth, trunkHeight)
        pygame.draw.rect(self.screen, COLORS['log'], trunk_rect)
        
        # Foliage (pyramid of squares)
        foliageSize = CELL_SIZE * 0.6
        foliage_rect = pygame.Rect(x - foliageSize/2, y - foliageSize/2, 
                                   foliageSize, foliageSize)
        pygame.draw.rect(self.screen, COLORS['tree'], foliage_rect)
        
        top_rect = pygame.Rect(x - foliageSize*0.3/2, y - foliageSize, 
                              foliageSize*0.3, foliageSize*0.3)
        pygame.draw.rect(self.screen, COLORS['tree_dark'], top_rect)
    
    @staticmethod
    def easeOutQuad(t):
        return 1 - (1 - t) * (1 - t)
    
    def run(self):
        running = True
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_r and self.gameOver:
                        self.reset()
            
            # Get currently pressed keys
            keys = pygame.key.get_pressed()
            
            # Handle input
            self.handleInput(keys)
            
            # Update game state
            self.update()
            
            # Draw everything
            self.draw()
            
            pygame.display.flip()
            self.clock.tick(FPS)
        
        pygame.quit()

if __name__ == "__main__":
    game = Game()
    game.run()

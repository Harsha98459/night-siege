"""
NIGHT SIEGE: CYBERPUNK MECHA - Evolved Arcade Edition
Controls: WASD/Arrows move | Mouse aim | Left Click shoot | SPACE dash | ESC quit
Requires: pygame (pip install pygame)
"""

import pygame
import random
import math
import array

pygame.init()
pygame.mixer.init(frequency=22050, size=-16, channels=2)

info = pygame.display.Info()
W, H = info.current_w, info.current_h
screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
clock = pygame.time.Clock()
pygame.mouse.set_visible(False)

# --- ADVANCED PROCEDURAL RETRO AUDIO ENGINE ---
def generate_sound(preset_type):
    """Procedurally builds retro SFX into memory using raw byte buffers."""
    sample_rate = 22050
    buffer = array.array('h')
    
    if preset_type == "laser":
        duration = 0.12
        for i in range(int(sample_rate * duration)):
            t = i / sample_rate
            freq = 800 * (1.0 - t / duration)
            val = int(16000 * math.sin(2 * math.pi * freq * t))
            buffer.extend([val, val])
            
    elif preset_type == "twin":
        duration = 0.15
        for i in range(int(sample_rate * duration)):
            t = i / sample_rate
            freq1 = 900 * (1.0 - t / duration)
            freq2 = 450 * (1.0 - t / duration)
            val = int(10000 * (math.sin(2 * math.pi * freq1 * t) + math.sin(2 * math.pi * freq2 * t)))
            buffer.extend([val, val])
            
    elif preset_type == "nova":
        duration = 0.35
        for i in range(int(sample_rate * duration)):
            t = i / sample_rate
            freq = 300 * (1.0 - t / duration)
            noise = random.randint(-8000, 8000) * (1.0 - t / duration)
            val = int(10000 * math.sin(2 * math.pi * freq * t) + noise)
            buffer.extend([val, val])

    elif preset_type == "dash":
        duration = 0.10
        for i in range(int(sample_rate * duration)):
            t = i / sample_rate
            freq = 150 + 1200 * (t / duration)
            val = int(12000 * math.sin(2 * math.pi * freq * t))
            buffer.extend([val, val])

    elif preset_type == "hit":
        duration = 0.15
        for i in range(int(sample_rate * duration)):
            t = i / sample_rate
            val = int(random.randint(-16000, 16000) * (1.0 - t / duration))
            buffer.extend([val, val])

    elif preset_type == "player_damage":
        duration = 0.4
        for i in range(int(sample_rate * duration)):
            t = i / sample_rate
            freq = 60 + random.randint(-20, 20)
            val = int(22000 * math.sin(2 * math.pi * freq * t) * (1.0 - t / duration))
            buffer.extend([val, val])

    return pygame.mixer.Sound(buffer)

def generate_robot_voice(phrase):
    """Synthesizes an 8-bit cyber voice announcement by chopping modulated waveforms."""
    sample_rate = 22050
    buffer = array.array('h')
    
    # Syllable timing and base frequencies depending on the statement
    if phrase == "START":
        # Game Started: Two distinct mechanical syllable hums
        syllables = [(0.15, 110), (0.12, 85), (0.22, 130)]
    elif phrase == "END":
        # Game Over: Falling dark system failure pitches
        syllables = [(0.25, 90), (0.35, 60)]
    elif phrase == "EXIT":
        # System Shutdown: Short diagnostic sequence
        syllables = [(0.12, 140), (0.18, 70)]
    else:
        return None

    for duration, base_freq in syllables:
        total_samples = int(sample_rate * duration)
        for i in range(total_samples):
            t = i / sample_rate
            # Detuned oscillators to achieve a cold, metallic chorus tone
            f1 = base_freq
            f2 = base_freq * 1.49  # Perfect fifth interval accent
            
            # Combine raw square waves (classic robotic buzz)
            wave1 = 1 if math.sin(2 * math.pi * f1 * t) > 0 else -1
            wave2 = 1 if math.sin(2 * math.pi * f2 * t) > 0 else -1
            
            # Ring modulation layer for authentic metallic buzz
            ring_mod = math.sin(2 * math.pi * 45 * t)
            
            # Calculate volume decay at frame edge to prevent audio crackles
            envelope = 1.0
            if i > total_samples - 400:
                envelope = (total_samples - i) / 400.0

            val = int(6000 * (wave1 + wave2) * ring_mod * envelope)
            buffer.extend([val, val])
            
        # Subtle mechanical gap separating distinct vocal tracks
        gap_samples = int(sample_rate * 0.04)
        for _ in range(gap_samples):
            buffer.extend([0, 0])

    return pygame.mixer.Sound(buffer)

# Build Audio Cache
snd_laser = generate_sound("laser")
snd_twin = generate_sound("twin")
snd_nova = generate_sound("nova")
snd_dash = generate_sound("dash")
snd_hit = generate_sound("hit")
snd_player_damage = generate_sound("player_damage")

# Robotic Speech Cache
voice_start = generate_robot_voice("START")
voice_end = generate_robot_voice("END")
voice_exit = generate_robot_voice("EXIT")

# Theme Palette (Cyberpunk Neon)
BG_COLOR = (10, 10, 18)
WHITE = (240, 245, 255)
CYAN = (0, 255, 240)
MAGENTA = (255, 0, 128)
YELLOW = (255, 230, 0)
PURPLE = (140, 20, 255)
DARK_BG = (20, 20, 35)

# Game State Data
player_pos = [W // 2, H // 2]
player_radius = 25
health = 100
score = 0
combo = 0
combo_timer = 0.0
bullets = []
enemies = []
particles = []
trails = []
announcements = []

# Dash Engine
dash_cooldown = 0.0
dash_timer = 0.0
dash_dir = [0, 0]
is_dashing = False

# Screen Shake Vector Space
screen_shake = 0.0

# Pre-Calculated Environmental Starfield
stars = [(random.randint(0, W), random.randint(0, H), random.uniform(1, 3)) for _ in range(80)]

wave = 1
enemies_to_spawn = 6
spawn_timer = 0.0

def add_particles(x, y, color, count=10, speed=6):
    for _ in range(count):
        particles.append({
            'x': x, 'y': y,
            'dx': random.uniform(-speed, speed),
            'dy': random.uniform(-speed, speed),
            'life': random.uniform(0.2, 0.5),
            'max_life': 0.5,
            'color': color,
            'size': random.randint(3, 7)
        })

def spawn_enemy():
    side = random.choice(['left', 'right', 'top', 'bottom'])
    if side == 'left': x, y = -50, random.randint(0, H)
    elif side == 'right': x, y = W + 50, random.randint(0, H)
    elif side == 'top': x, y = random.randint(0, W), -50
    else: x, y = random.randint(0, W), H + 50
    
    hp = 20 + (wave * 5)
    speed = random.uniform(1.8, 3.2) + (wave * 0.1)
    
    variant = random.choice(['alien_eye', 'cyber_skull', 'plasma_orb'])
    enemies.append({'x': x, 'y': y, 'size': 40, 'hp': hp, 'max_hp': hp, 'speed': speed, 'type': variant, 'pulse': random.uniform(0, 10)})

def fire_bullet(angle, origin_x, origin_y):
    dx = math.cos(angle)
    dy = math.sin(angle)
    bullets.append({
        'x': origin_x + dx * 20,
        'y': origin_y + dy * 20,
        'dx': dx * 900, 
        'dy': dy * 900
    })

def trigger_announcement(text, color):
    announcements.append({'text': text, 'color': color, 'y_offset': 0, 'alpha': 255})

# --- PLAY BOOTUP INITIALIZATION VOICE ---
if voice_start: 
    voice_start.play()

# Main Execution Loop
running = True
game_over = False
has_played_gameover_voice = False

while running:
    dt = clock.tick(144) / 1000.0
    if dt > 0.1: dt = 0.1

    if screen_shake > 0:
        screen_shake -= dt * 25
    else:
        screen_shake = 0

    ox = random.uniform(-screen_shake, screen_shake) if screen_shake > 0 else 0
    oy = random.uniform(-screen_shake, screen_shake) if screen_shake > 0 else 0

    keys = pygame.key.get_pressed()

    for event in pygame.event.get():
        if event.type == pygame.QUIT: 
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE: 
                if voice_exit:
                    voice_exit.play()
                    pygame.time.wait(400) # Give the system exit voice a brief window to complete playback
                running = False
            if event.key == pygame.K_SPACE:
                if game_over:
                    game_over = False
                    has_played_gameover_voice = False
                    health = 100
                    score = 0
                    combo = 0
                    wave = 1
                    enemies_to_spawn = 6
                    enemies.clear()
                    bullets.clear()
                    particles.clear()
                    trails.clear()
                    announcements.clear()
                    player_pos = [W // 2, H // 2]
                    if voice_start: voice_start.play()
                elif dash_cooldown <= 0 and (keys[pygame.K_a] or keys[pygame.K_d] or keys[pygame.K_w] or keys[pygame.K_s] or keys[pygame.K_LEFT] or keys[pygame.K_RIGHT] or keys[pygame.K_UP] or keys[pygame.K_DOWN]):
                    is_dashing = True
                    dash_timer = 0.12
                    dash_cooldown = 0.6
                    dash_dir = [0, 0]
                    if keys[pygame.K_a] or keys[pygame.K_LEFT]: dash_dir[0] = -1
                    if keys[pygame.K_d] or keys[pygame.K_RIGHT]: dash_dir[0] = 1
                    if keys[pygame.K_w] or keys[pygame.K_UP]: dash_dir[1] = -1
                    if keys[pygame.K_s] or keys[pygame.K_DOWN]: dash_dir[1] = 1
                    mag = math.hypot(dash_dir[0], dash_dir[1])
                    dash_dir = [dash_dir[0]/mag, dash_dir[1]/mag]
                    if snd_dash: snd_dash.play()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not game_over and not is_dashing:
            mx, my = pygame.mouse.get_pos()
            base_angle = math.atan2(my - (player_pos[1] + oy), mx - (player_pos[0] + ox))
            
            if combo < 6:
                fire_bullet(base_angle, player_pos[0], player_pos[1])
                screen_shake += 2.5
                if snd_laser: snd_laser.play()
            elif combo < 15:
                fire_bullet(base_angle - 0.12, player_pos[0], player_pos[1])
                fire_bullet(base_angle + 0.12, player_pos[0], player_pos[1])
                screen_shake += 4.5
                if snd_twin: snd_twin.play()
            else:
                for i in range(12):
                    fire_bullet(base_angle + (i * (math.pi / 6)), player_pos[0], player_pos[1])
                screen_shake += 8.0
                if snd_nova: snd_nova.play()
            
            add_particles(player_pos[0] + math.cos(base_angle)*30, player_pos[1] + math.sin(base_angle)*30, CYAN, count=4, speed=3)

    if not game_over:
        if dash_cooldown > 0: dash_cooldown -= dt
        if combo_timer > 0:
            combo_timer -= dt
            if combo_timer <= 0: 
                combo = 0
                trigger_announcement("COMBO LOST", MAGENTA)
                if snd_player_damage: snd_player_damage.play()
        
        if is_dashing:
            dash_timer -= dt
            player_pos[0] += dash_dir[0] * 1800 * dt
            player_pos[1] += dash_dir[1] * 1800 * dt
            trails.append({'x': player_pos[0], 'y': player_pos[1], 'alpha': 255})
            if dash_timer <= 0: is_dashing = False
        else:
            mx_dir, my_dir = 0, 0
            if keys[pygame.K_a] or keys[pygame.K_LEFT]: mx_dir = -1
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]: mx_dir = 1
            if keys[pygame.K_w] or keys[pygame.K_UP]: my_dir = -1
            if keys[pygame.K_s] or keys[pygame.K_DOWN]: my_dir = 1
            
            if mx_dir != 0 or my_dir != 0:
                mag = math.hypot(mx_dir, my_dir)
                speed = 460 * dt
                player_pos[0] += (mx_dir / mag) * speed
                player_pos[1] += (my_dir / mag) * speed

        player_pos[0] = max(player_radius, min(W - player_radius, player_pos[0]))
        player_pos[1] = max(player_radius, min(H - player_radius, player_pos[1]))

        if len(enemies) == 0 and enemies_to_spawn == 0:
            wave += 1
            enemies_to_spawn = 6 + (wave * 2)
            screen_shake = 16
            trigger_announcement(f"WAVE {wave} INCOMING", CYAN)
            if snd_dash: snd_dash.play()
            
        if enemies_to_spawn > 0:
            spawn_timer += dt
            if spawn_timer >= max(0.25, 1.4 - (wave * 0.08)):
                spawn_enemy()
                enemies_to_spawn -= 1
                spawn_timer = 0

        for e in enemies[:]:
            e['pulse'] += dt * 5  
            dx = player_pos[0] - e['x']
            dy = player_pos[1] - e['y']
            dist = math.hypot(dx, dy)
            if dist > 0:
                e['x'] += (dx / dist) * e['speed'] * dt * 60
                e['y'] += (dy / dist) * e['speed'] * dt * 60

            if dist < (player_radius + e['size'] // 2):
                if is_dashing:
                    e['hp'] -= 20
                    screen_shake += 4
                    add_particles(e['x'], e['y'], MAGENTA, count=6)
                    if snd_hit: snd_hit.play()
                    if e['hp'] <= 0:
                        score += 30
                        enemies.remove(e)
                else:
                    health -= 25
                    screen_shake = 15
                    combo = 0
                    add_particles(player_pos[0], player_pos[1], MAGENTA, count=20, speed=8)
                    if snd_player_damage: snd_player_damage.play()
                    enemies.remove(e)
                    if health <= 0: game_over = True

        for b in bullets[:]:
            b['x'] += b['dx'] * dt
            b['y'] += b['dy'] * dt
            
            if b['x'] < 0 or b['x'] > W or b['y'] < 0 or b['y'] > H:
                bullets.remove(b)
                continue
                
            for e in enemies[:]:
                edx = b['x'] - e['x']
                edy = b['y'] - e['y']
                if math.hypot(edx, edy) < (e['size'] // 2 + 5):
                    e['hp'] -= 10
                    bullets.remove(b)
                    add_particles(b['x'], b['y'], CYAN if combo < 15 else PURPLE, count=5)
                    if snd_hit: snd_hit.play()
                    
                    if e['hp'] <= 0:
                        score += 10 * (1 + combo // 5)
                        old_combo = combo
                        combo += 1
                        combo_timer = 3.8
                        screen_shake += 2.5
                        
                        if combo == 6 and old_combo < 6:
                            trigger_announcement("TWIN FIRESTORM UNLOCKED", YELLOW)
                        elif combo == 15 and old_combo < 15:
                            trigger_announcement("HYPER OMNI PLASMA UNLOCKED", PURPLE)
                            
                        add_particles(e['x'], e['y'], MAGENTA, count=14, speed=5)
                        enemies.remove(e)
                    break
    else:
        # Trigger terminal termination sequence audio block once on death
        if not has_played_gameover_voice:
            if voice_end: voice_end.play()
            has_played_gameover_voice = True

    for p in particles[:]:
        p['x'] += p['dx'] * dt * 60
        p['y'] += p['dy'] * dt * 60
        p['life'] -= dt
        if p['life'] <= 0: particles.remove(p)

    for t in trails[:]:
        t['alpha'] -= dt * 1000
        if t['alpha'] <= 0: trails.remove(t)
        
    for a in announcements[:]:
        a['y_offset'] -= dt * 40
        a['alpha'] -= dt * 160
        if a['alpha'] <= 0: announcements.remove(a)

    screen.fill(BG_COLOR)

    for sx, sy, size in stars:
        pygame.draw.circle(screen, (70, 75, 95), (int(sx + ox * 0.15), int(sy + oy * 0.15)), int(size))

    for t in trails:
        alpha = max(0, min(255, int(t['alpha'])))
        surf = pygame.Surface((player_radius*2, player_radius*2), pygame.SRCALPHA)
        pygame.draw.circle(surf, (*CYAN, int(alpha * 0.35)), (player_radius, player_radius), player_radius)
        screen.blit(surf, (int(t['x'] - player_radius + ox), int(t['y'] - player_radius + oy)))

    for e in enemies:
        ex, ey = int(e['x'] + ox), int(e['y'] + oy)
        r = e['size'] // 2
        pulse_val = math.sin(e['pulse']) * 3
        
        if e['type'] == 'alien_eye': 
            pygame.draw.circle(screen, MAGENTA, (ex, ey), int(r + pulse_val), 3)
            pygame.draw.rect(screen, MAGENTA, (ex - r + 6, ey - r + 6, r*2 - 12, r*2 - 12), border_radius=6)
            pygame.draw.circle(screen, YELLOW, (ex - 8, ey - 4), 5)
            pygame.draw.circle(screen, YELLOW, (ex + 8, ey - 4), 5)
            pygame.draw.rect(screen, WHITE, (ex - 10, ey + 6, 20, 4))
        elif e['type'] == 'cyber_skull': 
            pygame.draw.ellipse(screen, (240, 50, 100), (ex - r, ey - r, r*2, int(r*2 + pulse_val)), 4)
            pygame.draw.circle(screen, WHITE, (ex - 7, ey - 3), 6)
            pygame.draw.circle(screen, WHITE, (ex + 7, ey - 3), 6)
            pygame.draw.circle(screen, BG_COLOR, (ex - 7, ey - 3), 2)
            pygame.draw.circle(screen, BG_COLOR, (ex + 7, ey - 3), 2)
            pygame.draw.rect(screen, WHITE, (ex - 6, ey + r - 8, 12, 6), border_radius=2)
        else: 
            for j in range(3):
                pygame.draw.circle(screen, PURPLE, (ex + int(math.sin(e['pulse'] + j)*6), ey), r - j*4, 2)
            pygame.draw.circle(screen, WHITE, (ex, ey), 8)

        hp_pct = max(0, e['hp'] / e['max_hp'])
        pygame.draw.rect(screen, (50, 15, 25), (ex - r, ey + r + 6, r*2, 4))
        pygame.draw.rect(screen, MAGENTA, (ex - r, ey + r + 6, (r*2) * hp_pct, 4))

    for b in bullets:
        bullet_color = WHITE if combo < 15 else PURPLE
        pygame.draw.circle(screen, bullet_color, (int(b['x'] + ox), int(b['y'] + oy)), 6)
        pygame.draw.circle(screen, CYAN, (int(b['x'] + ox), int(b['y'] + oy)), 3)

    for p in particles:
        pct = max(0, p['life'] / p['max_life'])
        size = max(1, int(p['size'] * pct))
        pygame.draw.circle(screen, p['color'], (int(p['x'] + ox), int(p['y'] + oy)), size)

    px, py = int(player_pos[0] + ox), int(player_pos[1] + oy)
    mx, my = pygame.mouse.get_pos()
    angle = math.atan2(my - py, mx - px)
    
    pygame.draw.rect(screen, DARK_BG, (px - 26, py - 26, 52, 52), border_radius=8)
    pygame.draw.rect(screen, (40, 45, 60), (px - 24, py - 24, 48, 48), 3, border_radius=6)
    pygame.draw.circle(screen, CYAN if not is_dashing else WHITE, (px, py), 18)
    pygame.draw.circle(screen, BG_COLOR, (px, py), 14)
    
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    perp_x, perp_y = -sin_a, cos_a 
    
    barrel_len = 34
    b1_start = (px + perp_x * 6, py + perp_y * 6)
    b1_end = (px + cos_a * barrel_len + perp_x * 6, py + sin_a * barrel_len + perp_y * 6)
    b2_start = (px - perp_x * 6, py - perp_y * 6)
    b2_end = (px + cos_a * barrel_len - perp_x * 6, py + sin_a * barrel_len - perp_y * 6)
    
    pygame.draw.line(screen, WHITE, b1_start, b1_end, 5)
    pygame.draw.line(screen, WHITE, b2_start, b2_end, 5)
    pygame.draw.circle(screen, CYAN, (px, py), 8)

    pygame.draw.rect(screen, (35, 15, 20), (30, 30, 260, 14), border_radius=7)
    pygame.draw.rect(screen, CYAN if health > 35 else MAGENTA, (30, 30, 260 * (health / 100), 14), border_radius=7)

    font_ui = pygame.font.Font(None, 28)
    font_bold = pygame.font.Font(None, 42)
    
    for a in announcements:
        alpha = max(0, min(255, int(a['alpha'])))
        ann_surf = font_bold.render(a['text'], True, a['color'])
        ann_surf.set_alpha(alpha)
        screen.blit(ann_surf, (W // 2 - ann_surf.get_width() // 2, H // 3 + a['y_offset']))

    if combo > 0:
        combo_ratio = combo_timer / 3.8
        pygame.draw.rect(screen, (30, 30, 45), (30, 52, 140, 6), border_radius=3)
        pygame.draw.rect(screen, YELLOW if combo < 15 else PURPLE, (30, 52, 140 * combo_ratio, 6), border_radius=3)
        screen.blit(font_bold.render(f"{combo} STREAK", True, YELLOW if combo < 15 else PURPLE), (30, 68))

    screen.blit(font_ui.render(f"SCORE: {score}", True, WHITE), (30, 108))
    screen.blit(font_ui.render(f"WAVE STATUS: {wave}", True, WHITE), (W - 180, 30))
    
    if dash_cooldown > 0:
        pygame.draw.rect(screen, (40, 40, 55), (W - 180, 60, 120, 6), border_radius=3)
        pygame.draw.rect(screen, CYAN, (W - 180, 60, 120 * (1 - dash_cooldown / 0.6), 6), border_radius=3)
    else:
        screen.blit(font_ui.render("WARP DASH READY", True, CYAN), (W - 180, 56))

    pygame.draw.circle(screen, MAGENTA if combo >= 15 else CYAN, (mx, my), 10, 2)
    pygame.draw.line(screen, WHITE, (mx - 4, my), (mx + 4, my), 2)
    pygame.draw.line(screen, WHITE, (mx, my - 4), (mx, my + 4), 2)

    for y in range(0, H, 4):
        pygame.draw.line(screen, (0, 0, 0, 15), (0, y), (W, y))

    if game_over:
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((8, 5, 15, 240))
        screen.blit(overlay, (0, 0))
        
        t1 = pygame.font.Font(None, 84).render("MECHA DEPLOYMENT FAILURE", True, MAGENTA)
        t2 = font_bold.render(f"FINAL SCORE COMPLIED: {score}", True, WHITE)
        t3 = font_ui.render("STRIKE SPACEBAR TO INITIALIZE REBOOT SYSTEM", True, YELLOW)
        
        screen.blit(t1, (W // 2 - t1.get_width() // 2, H // 2 - 90))
        screen.blit(t2, (W // 2 - t2.get_width() // 2, H // 2 + 10))
        screen.blit(t3, (W // 2 - t3.get_width() // 2, H // 2 + 75))

    pygame.display.flip()

pygame.quit()
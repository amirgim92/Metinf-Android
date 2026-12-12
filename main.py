import pygame, random, os, sys, json, math, webbrowser
try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    def fa_text(value):
        value = str(value)
        if any('\u0600' <= ch <= '\u06ff' for ch in value):
            return get_display(arabic_reshaper.reshape(value))
        return value
except Exception:
    def fa_text(value):
        return str(value)

pygame.init()
pygame.mixer.init()
W, H = 1000, 600
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Metinf")
fullscreen = False
clock = pygame.time.Clock()

ROOT = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.join(ROOT, "assets")
def asset(name): return os.path.join(ASSET, name)

font_big = pygame.font.SysFont("arial", 64, bold=True)
font = pygame.font.SysFont("tahoma", 24, bold=True)
font_small = pygame.font.SysFont("tahoma", 20)
font_fa = pygame.font.SysFont("tahoma", 42, bold=True)
font_button = pygame.font.SysFont("tahoma", 23, bold=True)

def load_image(name):
    try:
        return pygame.image.load(asset(name)).convert_alpha()
    except Exception:
        return None

faces = {k: load_image(v) for k, v in {
    "start":"start.png", "happy":"happy.png", "sad":"sad.png"
}.items()}

def load_sound(name):
    try: return pygame.mixer.Sound(asset(name))
    except Exception: return None

jump_sound = load_sound("jump.wav")
game_music = load_sound("game_music.wav")
try:
    pygame.mixer.music.load(asset("menu_music.mp3"))
except Exception:
    pass

# Android apps cannot write into the packaged assets directory.
SAVE_DIR = os.environ.get("ANDROID_PRIVATE", ROOT)
SAVE = os.path.join(SAVE_DIR, "metinf_record.json")

def open_support_link():
    url = "https://daramet.com/AmirDorix"
    try:
        # Android's browser handler normally opens the default browser.
        webbrowser.open(url)
    except Exception:
        pass
def get_record():
    try:
        with open(SAVE, "r", encoding="utf-8") as f: return int(json.load(f).get("record", 0))
    except Exception: return 0
def save_record(v):
    with open(SAVE, "w", encoding="utf-8") as f: json.dump({"record": int(v)}, f)

record = get_record()
state = "menu"
music_volume = 0.65
sfx_volume = 0.8
music_on = True
tea_count = 0
player_y = 0
player_vy = 0
ground = 485
obstacles, teas = [], []
spawn_timer = 0
tea_timer = 0
speed = 6.0
game_over_timer = 0
face_mode = "start"
run_time = 0

def set_music():
    pygame.mixer.music.set_volume(music_volume if music_on else 0)
def start_menu_music():
    try:
        pygame.mixer.music.stop()
        pygame.mixer.music.play(-1)
        set_music()
    except Exception: pass
def start_game_music():
    try:
        pygame.mixer.music.stop()
        if game_music:
            game_music.set_volume(music_volume if music_on else 0)
            game_music.play(-1)
    except Exception: pass
def stop_game_music():
    try:
        if game_music: game_music.stop()
    except Exception: pass
def draw_text(text, fnt, color, x, y, center=True):
    surf = fnt.render(fa_text(text), True, color)
    rect = surf.get_rect(center=(x,y) if center else (x,y))
    screen.blit(surf, rect)

def draw_background():
    screen.fill((16, 20, 42))
    # layered night sky
    pygame.draw.circle(screen, (255, 220, 140), (820, 95), 42)
    for i in range(7):
        x = (i*175 - (pygame.time.get_ticks()//25)%175)
        pygame.draw.rect(screen, (26, 34, 65), (x, 330, 100, 155))
        pygame.draw.rect(screen, (40, 54, 91), (x+18, 355, 14, 18))
        pygame.draw.rect(screen, (40, 54, 91), (x+53, 390, 14, 18))
    pygame.draw.rect(screen, (37, 27, 47), (0, ground+80, W, H-ground))
    pygame.draw.line(screen, (250, 190, 90), (0, ground+80), (W, ground+80), 5)
    for x in range(0, W, 55):
        pygame.draw.line(screen, (70, 56, 76), (x, ground+88), (x-28, H), 2)

def draw_face(key, x, y, size=100):
    im = faces.get(key)
    if im:
        im2 = pygame.transform.smoothscale(im, (size, int(size*1.27)))
        rect = im2.get_rect(midbottom=(x,y))
        screen.blit(im2, rect)
    else:
        pygame.draw.circle(screen, (235, 190, 150), (x,y-size//2), size//2)

def draw_tea(x, y):
    # Cartoon tea cup pickup
    pygame.draw.rect(screen, (250, 245, 230), (x-15,y-15,28,25), border_radius=5)
    pygame.draw.rect(screen, (120, 65, 35), (x-12,y-11,22,6), border_radius=3)
    pygame.draw.arc(screen, (250,245,230), (x+7,y-12,x+27,y+9), -1.5, 1.5, 4)
    pygame.draw.line(screen, (235,235,240), (x-19,y+12), (x+18,y+12), 3)
    pygame.draw.arc(screen, (190,220,245), (x-7,y-30,x+3,y-17), 0.5, 2.5, 2)

def button(rect, label, active=True):
    color = (42, 190, 150) if active else (80, 85, 110)
    pygame.draw.rect(screen, color, rect, border_radius=14)
    pygame.draw.rect(screen, (210,240,235), rect, 2, border_radius=14)
    # Fit button captions so Persian labels never spill outside the button.
    fnt = font_button
    caption = fa_text(label)
    while fnt.size(caption)[0] > rect.width - 24 and fnt.get_height() > 14:
        fnt = pygame.font.SysFont("tahoma", fnt.get_height() - 2, bold=True)
    surf = fnt.render(caption, True, (255,255,255))
    screen.blit(surf, surf.get_rect(center=rect.center))

def reset_game():
    global tea_count, player_y, player_vy, obstacles, teas, spawn_timer, tea_timer, speed, face_mode, state, run_time
    tea_count, player_y, player_vy = 0, 0, 0
    run_time = 0
    obstacles, teas = [], []
    spawn_timer, tea_timer = 65, 45
    speed = 6.0
    face_mode = "start"
    state = "playing"
    start_game_music()

def draw_menu():
    draw_background()
    draw_text("METINF", font_big, (255, 220, 125), W//2, 55)
    draw_text("بازی ماجراجویی متی", font_fa, (220, 230, 255), W//2, 112)
    draw_face("start", W//2, 285, 96)
    button(pygame.Rect(340, 305, 320, 42), "شروع بازی")
    button(pygame.Rect(340, 355, 320, 42), "تنظیمات")
    button(pygame.Rect(340, 405, 320, 42), "اطلاعات سازنده")
    button(pygame.Rect(340, 455, 320, 42), "حمایت از سازنده")
    button(pygame.Rect(340, 505, 320, 42), "خروج")

def draw_settings():
    draw_background()
    draw_text("تنظیمات", font_fa, (255,220,125), W//2, 90)
    draw_text("میزان صدای موسیقی", font_fa, (255,255,255), W//2, 185)
    pygame.draw.rect(screen, (70,80,110), (330,225,340,18), border_radius=8)
    pygame.draw.rect(screen, (60,210,165), (330,225,int(340*music_volume),18), border_radius=8)
    pygame.draw.circle(screen, (255,255,255), (330+int(340*music_volume),234), 13)
    draw_text(f"{int(music_volume*100)}٪", font_small, (255,255,255), W//2, 265)
    draw_text("میزان صدای افکت‌ها", font_fa, (255,255,255), W//2, 325)
    pygame.draw.rect(screen, (70,80,110), (330,365,340,18), border_radius=8)
    pygame.draw.rect(screen, (60,210,165), (330,365,int(340*sfx_volume),18), border_radius=8)
    pygame.draw.circle(screen, (255,255,255), (330+int(340*sfx_volume),374), 13)
    button(pygame.Rect(370, 425, 260, 48), "موسیقی: روشن" if music_on else "موسیقی: خاموش")
    button(pygame.Rect(370, 495, 260, 48), "بازگشت به منو")

def draw_about():
    draw_background()
    draw_text("اطلاعات سازنده", font_fa, (255,220,125), W//2, 115)
    pygame.draw.rect(screen, (31, 43, 70), (230, 190, 540, 220), border_radius=24)
    pygame.draw.rect(screen, (75, 205, 165), (230, 190, 540, 220), 3, border_radius=24)
    draw_text("نام سازنده", font_fa, (205,220,245), W//2, 245)
    draw_text("AmirDorix", font_big, (255,220,125), W//2, 305)
    draw_text("آیدی روبیکا: @AmirDorixPV", font_fa, (255,255,255), W//2, 365)
    button(pygame.Rect(370, 465, 260, 52), "بازگشت به منو")

def draw_game():
    draw_background()
    draw_text(f"چای: {tea_count}", font_fa, (255,235,170), 110, 42)
    draw_text(f"رکورد: {record}", font_fa, (210,225,255), 850, 42)
    draw_face("start", 145, int(ground+80-player_y), 82)
    for ob in obstacles:
        x,y,w,h = ob
        pygame.draw.rect(screen, (210,90,75), (x,y,w,h), border_radius=8)
        pygame.draw.rect(screen, (255,180,120), (x+5,y+5,w-10,8), border_radius=4)
    for t in teas: draw_tea(int(t[0]), int(t[1]))
    draw_text("برای پرش صفحه را لمس کن", font_fa, (215,225,245), W//2, 555)

def draw_game_over():
    # Dramatic game-over screen
    screen.fill((10, 10, 25))
    for i in range(12):
        x = (i * 97 + pygame.time.get_ticks() // 18) % W
        pygame.draw.circle(screen, (42, 30, 65), (x, (i*53) % H), 3)
    pygame.draw.rect(screen, (29, 22, 48), (105, 38, 790, 520), border_radius=30)
    pygame.draw.rect(screen, (190, 70, 105), (105, 38, 790, 520), 3, border_radius=30)
    draw_text("تو باختی!", font_fa, (255,105,125), W//2, 105)
    draw_text("پایان بازی", font_fa, (255,220,230), W//2, 157)
    draw_face("sad", W//2, 350, 155)
    # Result cards
    pygame.draw.rect(screen, (48, 39, 68), (205, 385, 270, 75), border_radius=16)
    pygame.draw.rect(screen, (48, 39, 68), (525, 385, 270, 75), border_radius=16)
    draw_text(f"چای: {tea_count}", font_fa, (255,225,145), 340, 422)
    draw_text(f"رکورد: {record}", font_fa, (180,225,255), 660, 422)
    if tea_count >= record and tea_count > 0:
        draw_text("رکورد جدید!", font_fa, (255,220,110), W//2, 480)
    button(pygame.Rect(290, 505, 190, 48), "تلاش دوباره")
    button(pygame.Rect(520, 505, 190, 48), "منوی اصلی")

def main():
    global state, music_on, music_volume, sfx_volume, record, player_y, player_vy, fullscreen
    global spawn_timer, tea_timer, speed, obstacles, teas, tea_count, face_mode, game_over_timer, run_time
    start_menu_music()
    running = True
    while running:
        dt = clock.tick(60)
        mx,my = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    try:
                        pygame.display.toggle_fullscreen()
                        fullscreen = not fullscreen
                    except Exception:
                        pass
                elif state == "playing" and event.key == pygame.K_SPACE and player_y <= 0:
                    player_vy = 17
                    if jump_sound:
                        jump_sound.set_volume(sfx_volume)
                        jump_sound.play()
                elif event.key == pygame.K_ESCAPE:
                    if state == "playing":
                        state = "menu"; stop_game_music(); start_menu_music()
                    elif state in ("settings","about","gameover"):
                        state = "menu"; start_menu_music()
            elif event.type == pygame.FINGERDOWN:
                tx = int(event.x * W)
                ty = int(event.y * H)
                if state == "playing":
                    if player_y <= 0:
                        player_vy = 17
                        if jump_sound:
                            jump_sound.set_volume(sfx_volume)
                            jump_sound.play()
                else:
                    mx, my = tx, ty
                    # Reuse the same menu hit-testing as mouse input.
                    if state == "menu":
                        if pygame.Rect(340,305,320,42).collidepoint(mx,my): reset_game()
                        elif pygame.Rect(340,355,320,42).collidepoint(mx,my): state="settings"
                        elif pygame.Rect(340,405,320,42).collidepoint(mx,my): state="about"
                        elif pygame.Rect(340,455,320,42).collidepoint(mx,my): open_support_link()
                        elif pygame.Rect(340,505,320,42).collidepoint(mx,my): running=False
                    elif state == "settings":
                        if 215 <= my <= 250 and 330 <= mx <= 670:
                            music_volume = (mx-330)/340; set_music()
                            if game_music: game_music.set_volume(music_volume if music_on else 0)
                        elif 355 <= my <= 390 and 330 <= mx <= 670:
                            sfx_volume = (mx-330)/340
                        elif pygame.Rect(370,425,260,48).collidepoint(mx,my):
                            music_on = not music_on; set_music()
                            if game_music: game_music.set_volume(music_volume if music_on else 0)
                        elif pygame.Rect(370,495,260,48).collidepoint(mx,my):
                            state="menu"; start_menu_music()
                    elif state == "about":
                        if pygame.Rect(370,465,260,52).collidepoint(mx,my): state="menu"
                    elif state == "gameover":
                        if pygame.Rect(290,505,190,48).collidepoint(mx,my): reset_game()
                        elif pygame.Rect(520,505,190,48).collidepoint(mx,my):
                            state="menu"; start_menu_music()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if state == "menu":
                    if pygame.Rect(340,305,320,42).collidepoint(mx,my): reset_game()
                    elif pygame.Rect(340,355,320,42).collidepoint(mx,my): state="settings"
                    elif pygame.Rect(340,405,320,42).collidepoint(mx,my): state="about"
                    elif pygame.Rect(340,455,320,42).collidepoint(mx,my): open_support_link()
                    elif pygame.Rect(340,505,320,42).collidepoint(mx,my): running=False
                elif state == "settings":
                    if 215 <= my <= 250 and 330 <= mx <= 670:
                        music_volume = (mx-330)/340; set_music()
                        if game_music: game_music.set_volume(music_volume if music_on else 0)
                    elif 355 <= my <= 390 and 330 <= mx <= 670:
                        sfx_volume = (mx-330)/340
                    elif pygame.Rect(370,425,260,48).collidepoint(mx,my):
                        music_on = not music_on; set_music()
                        if game_music: game_music.set_volume(music_volume if music_on else 0)
                    elif pygame.Rect(370,495,260,48).collidepoint(mx,my):
                        state="menu"; start_menu_music()
                elif state == "about":
                    if pygame.Rect(370,465,260,52).collidepoint(mx,my): state="menu"
                elif state == "gameover":
                    if pygame.Rect(290,505,190,48).collidepoint(mx,my): reset_game()
                    elif pygame.Rect(520,505,190,48).collidepoint(mx,my):
                        state="menu"; start_menu_music()
        if state == "playing":
            run_time += dt / 1000.0
            player_y += player_vy
            player_vy -= 0.9
            if player_y < 0: player_y,player_vy = 0,0
            spawn_timer -= 1; tea_timer -= 1
            if spawn_timer <= 0:
                h = random.randint(45,75)
                obstacles.append([W+20, ground+80-h, random.randint(32,48), h])
                difficulty = min(1.0, run_time / 150.0)
                spawn_timer = random.randint(int(82 - 25*difficulty), int(112 - 32*difficulty))
            if tea_timer <= 0:
                teas.append([W+20, ground+20-random.randint(0,80)])
                tea_timer = random.randint(58, 88)
            for ob in obstacles: ob[0] -= speed
            for t in teas: t[0] -= speed
            obstacles = [o for o in obstacles if o[0] > -70]
            teas = [t for t in teas if t[0] > -40]
            # Character collision area
            px, py = 145, ground+80-player_y
            player_rect = pygame.Rect(px-34, py-100, 68, 95)
            for ob in obstacles:
                if player_rect.colliderect(pygame.Rect(ob[0],ob[1],ob[2],ob[3])):
                    state="gameover"; stop_game_music()
                    if tea_count > record:
                        record=tea_count; save_record(record)
                    break
            for t in teas[:]:
                if player_rect.colliderect(pygame.Rect(t[0]-18,t[1]-20,38,38)):
                    tea_count += 1; teas.remove(t)
            speed = min(13.5, 6.0 + run_time * 0.035)
            # Later rounds spawn obstacles more often and occasionally make them taller.
            if run_time > 25 and random.random() < 0.003:
                spawn_timer = min(spawn_timer, 22)
        if state == "menu": draw_menu()
        elif state == "settings": draw_settings()
        elif state == "about": draw_about()
        elif state == "playing": draw_game()
        elif state == "gameover": draw_game_over()
        pygame.display.flip()
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()

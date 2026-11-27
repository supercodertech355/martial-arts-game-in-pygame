import math
import random
import pygame

pygame.init()

WIDTH, HEIGHT = 960, 640
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Yen Warrior")
CLOCK = pygame.time.Clock()

FONT = pygame.font.SysFont("arial", 22)
BIG_FONT = pygame.font.SysFont("arial", 48, bold=True)

BG = (24, 28, 36)
WHITE = (240, 240, 240)
GOLD = (255, 205, 65)
RED = (220, 70, 70)
BLUE = (90, 170, 245)
GREEN = (90, 210, 125)

WEAPONS = {
    "Fists":   {"cost": 0,   "damage": 18, "reach": 60, "cooldown": 0.36, "color": WHITE},
    "Sword":   {"cost": 40,  "damage": 30, "reach": 82, "cooldown": 0.42, "color": (190, 220, 255)},
    "Daggers": {"cost": 75,  "damage": 22, "reach": 72, "cooldown": 0.20, "color": (255, 170, 80)},
    "Katana":  {"cost": 120, "damage": 48, "reach": 112, "cooldown": 0.55, "color": (255, 90, 110)},
}

MISSIONS = [
    {"name": "Training Grounds", "count": 7,  "types": ["jumper", "runner"]},
    {"name": "The Fast Dojo",   "count": 10, "types": ["runner", "runner", "swordsman"]},
    {"name": "Blade Masters",   "count": 13, "types": ["jumper", "runner", "swordsman"]},
    {"name": "The Final Trial", "count": 17, "types": ["jumper", "runner", "swordsman"]},
]


def draw_text(text, x, y, color=WHITE, font=FONT, center=False):
    image = font.render(str(text), True, color)
    rect = image.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    SCREEN.blit(image, rect)


class Player:
    def __init__(self):
        self.pos = pygame.Vector2(WIDTH / 2, HEIGHT / 2)
        self.radius = 17
        self.hp = 100
        self.max_hp = 100
        self.yen = 0
        self.unlocked = {"Fists"}
        self.weapon = "Fists"
        self.attack_timer = 0
        self.invulnerable = 0

    def move(self, keys, dt):
        direction = pygame.Vector2(
            keys[pygame.K_d] - keys[pygame.K_a],
            keys[pygame.K_s] - keys[pygame.K_w],
        )
        if direction.length_squared() > 0:
            direction = direction.normalize()
            self.pos += direction * 250 * dt

        self.pos.x = max(self.radius, min(WIDTH - self.radius, self.pos.x))
        self.pos.y = max(self.radius + 60, min(HEIGHT - self.radius, self.pos.y))

    def attack(self, enemies, mouse_pos):
        weapon = WEAPONS[self.weapon]
        if self.attack_timer > 0:
            return

        self.attack_timer = weapon["cooldown"]
        aim = pygame.Vector2(mouse_pos) - self.pos
        if aim.length_squared() == 0:
            aim = pygame.Vector2(1, 0)
        aim = aim.normalize()

        for enemy in enemies:
            offset = enemy.pos - self.pos
            distance = offset.length()
            if distance > weapon["reach"] + enemy.radius or distance == 0:
                continue

            direction = offset.normalize()
            if aim.dot(direction) > 0.25:
                enemy.hp -= weapon["damage"]

    def hurt(self, damage):
        if self.invulnerable <= 0:
            self.hp -= damage
            self.invulnerable = 0.65


class Enemy:
    def __init__(self, kind, position):
        self.kind = kind
        self.pos = pygame.Vector2(position)
        self.radius = 15
        self.hp = 35
        self.speed = 90
        self.damage = 10
        self.color = GREEN
        self.attack_timer = random.uniform(0.3, 1.0)
        self.leap_timer = 1.2
        self.leaping = 0

        if kind == "jumper":
            self.hp = 42
            self.speed = 65
            self.damage = 14
            self.color = (180, 110, 240)
        elif kind == "runner":
            self.hp = 25
            self.speed = 175
            self.damage = 8
            self.color = (245, 155, 65)
        elif kind == "swordsman":
            self.hp = 65
            self.speed = 72
            self.damage = 18
            self.color = (230, 75, 85)
            self.radius = 18

    def update(self, player, dt):
        self.attack_timer -= dt
        to_player = player.pos - self.pos
        distance = to_player.length()
        if distance == 0:
            return

        direction = to_player.normalize()

        if self.kind == "jumper":
            self.leap_timer -= dt
            if self.leaping > 0:
                self.pos += direction * 320 * dt
                self.leaping -= dt
                if distance < 34:
                    player.hurt(self.damage)
            elif self.leap_timer <= 0:
                self.leaping = 0.27
                self.leap_timer = 1.8
            else:
                self.pos += direction * self.speed * dt

        elif self.kind == "runner":
            self.pos += direction * self.speed * dt
            if distance < 30 and self.attack_timer <= 0:
                player.hurt(self.damage)
                self.attack_timer = 0.8

        else:  # swordsman
            if distance > 48:
                self.pos += direction * self.speed * dt
            elif self.attack_timer <= 0:
                player.hurt(self.damage)
                self.attack_timer = 1.15


def random_spawn():
    side = random.choice(("top", "bottom", "left", "right"))
    if side == "top":
        return random.randint(20, WIDTH - 20), 75
    if side == "bottom":
        return random.randint(20, WIDTH - 20), HEIGHT - 20
    if side == "left":
        return 20, random.randint(75, HEIGHT - 20)
    return WIDTH - 20, random.randint(75, HEIGHT - 20)


def start_mission(index):
    mission = MISSIONS[index]
    return {
        "index": index,
        "spawned": 0,
        "spawn_timer": 0,
        "enemies": [],
        "complete": False,
        "name": mission["name"],
    }


def main():
    player = Player()
    mission = start_mission(0)
    state = "title"
    shop_open = False
    running = True

    while running:
        dt = min(CLOCK.tick(60) / 1000, 0.04)
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:
                if state == "title" and event.key == pygame.K_RETURN:
                    state = "playing"

                elif state == "playing":
                    if event.key == pygame.K_b:
                        shop_open = not shop_open
                    elif event.key == pygame.K_ESCAPE:
                        shop_open = False
                    elif event.key == pygame.K_n and mission["complete"]:
                        next_index = min(mission["index"] + 1, len(MISSIONS) - 1)
                        if mission["index"] < len(MISSIONS) - 1:
                            mission = start_mission(next_index)
                            state = "playing"
                        else:
                            state = "victory"
                    elif shop_open and event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                        choices = ["Sword", "Daggers", "Katana"]
                        weapon_name = choices[event.key - pygame.K_1]
                        weapon = WEAPONS[weapon_name]
                        if weapon_name in player.unlocked:
                            player.weapon = weapon_name
                        elif player.yen >= weapon["cost"]:
                            player.yen -= weapon["cost"]
                            player.unlocked.add(weapon_name)
                            player.weapon = weapon_name

                if state in ("gameover", "victory") and event.key == pygame.K_RETURN:
                    player = Player()
                    mission = start_mission(0)
                    state = "title"

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if state == "playing" and not shop_open and not mission["complete"]:
                    player.attack(mission["enemies"], mouse_pos)

        keys = pygame.key.get_pressed()

        if state == "playing" and not shop_open and not mission["complete"]:
            player.move(keys, dt)
            player.attack_timer = max(0, player.attack_timer - dt)
            player.invulnerable = max(0, player.invulnerable - dt)

            mission_data = MISSIONS[mission["index"]]
            mission["spawn_timer"] -= dt

            if (mission["spawned"] < mission_data["count"]
                    and mission["spawn_timer"] <= 0):
                kind = random.choice(mission_data["types"])
                mission["enemies"].append(Enemy(kind, random_spawn()))
                mission["spawned"] += 1
                mission["spawn_timer"] = 0.75

            for enemy in mission["enemies"]:
                enemy.update(player, dt)

            survivors = []
            for enemy in mission["enemies"]:
                if enemy.hp <= 0:
                    player.yen += 10
                else:
                    survivors.append(enemy)
            mission["enemies"] = survivors

            if (mission["spawned"] >= mission_data["count"]
                    and not mission["enemies"]):
                mission["complete"] = True
                player.yen += 25

            if player.hp <= 0:
                state = "gameover"

        SCREEN.fill(BG)

        # Simple arena floor
        for x in range(0, WIDTH, 48):
            pygame.draw.line(SCREEN, (31, 36, 45), (x, 60), (x, HEIGHT), 1)
        for y in range(60, HEIGHT, 48):
            pygame.draw.line(SCREEN, (31, 36, 45), (0, y), (WIDTH, y), 1)

        pygame.draw.rect(SCREEN, (15, 18, 24), (0, 0, WIDTH, 58))
        draw_text(f"HP: {max(0, player.hp)}", 18, 17, RED)
        pygame.draw.rect(SCREEN, (65, 35, 40), (100, 20, 150, 18))
        pygame.draw.rect(SCREEN, RED, (100, 20, max(0, 150 * player.hp / player.max_hp), 18))
        draw_text(f"Yen: ¥{player.yen}", 275, 17, GOLD)
        draw_text(f"Weapon: {player.weapon}", 410, 17)
        draw_text(f"Mission: {mission['name']}", 620, 17)

        if state == "title":
            draw_text("YEN WARRIOR", WIDTH // 2, 230, GOLD, BIG_FONT, center=True)
            draw_text("Defeat enemies, earn yen, and unlock weapons.", WIDTH // 2, 300, WHITE, FONT, center=True)
            draw_text("Press ENTER to start", WIDTH // 2, 370, GREEN, FONT, center=True)

        elif state == "playing":
            for enemy in mission["enemies"]:
                pygame.draw.circle(SCREEN, enemy.color, enemy.pos, enemy.radius)
                bar_width = 34
                pygame.draw.rect(SCREEN, (70, 35, 35),
                                 (enemy.pos.x - bar_width / 2, enemy.pos.y - 25, bar_width, 5))
                pygame.draw.rect(SCREEN, RED,
                                 (enemy.pos.x - bar_width / 2, enemy.pos.y - 25,
                                  max(0, bar_width * enemy.hp / 65), 5))

            player_color = BLUE if player.invulnerable <= 0 else WHITE
            pygame.draw.circle(SCREEN, player_color, player.pos, player.radius)

            aim = pygame.Vector2(mouse_pos) - player.pos
            if aim.length_squared() > 0:
                aim.scale_to_length(34)
                pygame.draw.line(SCREEN, WHITE, player.pos, player.pos + aim, 3)

            draw_text("WASD move  |  Click/SPACE attack  |  B shop", 18, HEIGHT - 32, (190, 195, 205))

            if keys[pygame.K_SPACE] and not shop_open and not mission["complete"]:
                player.attack(mission["enemies"], mouse_pos)

            if shop_open:
                pygame.draw.rect(SCREEN, (18, 22, 30), (230, 145, 500, 350))
                pygame.draw.rect(SCREEN, GOLD, (230, 145, 500, 350), 2)
                draw_text("WEAPON SHOP", WIDTH // 2, 180, GOLD, BIG_FONT, center=True)
                draw_text(f"Your yen: ¥{player.yen}", WIDTH // 2, 235, WHITE, FONT, center=True)

                for i, name in enumerate(("Sword", "Daggers", "Katana"), start=1):
                    weapon = WEAPONS[name]
                    if name in player.unlocked:
                        status_text = "UNLOCKED — press to equip"
                    else:
                        status_text = f"Cost: ¥{weapon['cost']}"
                    draw_text(f"{i}. {name} — {status_text}", 285, 285 + (i - 1) * 48,
                              weapon["color"])
                draw_text("Press B or ESC to close", WIDTH // 2, 455, WHITE, FONT, center=True)

            if mission["complete"]:
                pygame.draw.rect(SCREEN, (18, 22, 30), (250, 235, 460, 150))
                pygame.draw.rect(SCREEN, GREEN, (250, 235, 460, 150), 2)
                draw_text("MISSION COMPLETE!", WIDTH // 2, 270, GREEN, BIG_FONT, center=True)
                if mission["index"] < len(MISSIONS) - 1:
                    draw_text("Press N for the next mission", WIDTH // 2, 330, WHITE, FONT, center=True)
                else:
                    draw_text("Press N to finish the final trial", WIDTH // 2, 330, WHITE, FONT, center=True)

        elif state == "gameover":
            draw_text("GAME OVER", WIDTH // 2, 260, RED, BIG_FONT, center=True)
            draw_text("Press ENTER to try again", WIDTH // 2, 330, WHITE, FONT, center=True)

        elif state == "victory":
            draw_text("YOU ARE THE YEN WARRIOR!", WIDTH // 2, 255, GOLD, BIG_FONT, center=True)
            draw_text("Press ENTER to play again", WIDTH // 2, 330, WHITE, FONT, center=True)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()

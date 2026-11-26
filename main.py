"""
COLOUR SWITCH GAME - ENDLESS FUN GAME
Kivy game for Android / Desktop.

Controls:
  Tap / SPACE  = jump
  Pause button / ESC / Android back = pause
  R = restart (on game over)

Rules:
  - The ball can only pass through the ring segment that has ITS colour.
  - Touching a different colour = game over.
  - Collect the star in the middle of each ring to score.
  - The multi-colour circle between rings changes your ball colour.
"""

import os
import random
import math

from kivy.app import App
from kivy.uix.widget import Widget
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle, Mesh
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.text import Label as CoreLabel
from kivy.core.audio import SoundLoader
from kivy.storage.jsonstore import JsonStore

from dashboard import Dashboard
from settings import GameSettings, SettingsScreen
from ui_helpers import TextCache
from obstacles import Obstacle, stage_for_score
from effects import Trail, draw_glow, StageBanner, ScreenFlash
from ads import AdsManager
from store import Wallet, StoreScreen, draw_ball
from iap import IAPManager
from coin_packages import CoinShopScreen
from daily_reward import DailyRewardState, DailyRewardScreen
from leaderboard import LeaderboardManager, LeaderboardScreen
from phone_auth import PhoneAuthManager
from login import LoginScreen


GAME_TITLE = "COLOUR SWITCH"

COLORS = [
    (0.93, 0.10, 0.45, 1),   # 0 Pink
    (0.98, 0.85, 0.15, 1),   # 1 Yellow
    (0.20, 0.85, 0.95, 1),   # 2 Cyan
    (0.55, 0.20, 0.85, 1),   # 3 Purple
]

# ---- Base sizes (designed for a ~400 x 700 screen, scaled automatically) ----
BASE_GRAVITY = -1300.0
BASE_JUMP = 520.0
BASE_BALL_RADIUS = 12
BASE_RING_RADIUS = 90
BASE_RING_WIDTH = 20
BASE_GAP = 400
BASE_FIRST_Y = 380
BASE_START_Y = 150
BASE_STAR_RADIUS = 11

ASSETS_SOUND_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "assets", "sounds"
)


class ColorSwitcher:
    def __init__(self, world_y):
        self.world_y = world_y
        self.collected = False


class Particle:
    def __init__(self, x, y, color, size):
        self.x = x
        self.y = y
        self.vx = random.uniform(-180, 180) * size
        self.vy = random.uniform(-180, 180) * size
        self.life = 0.5
        self.color = color
        self.size = size

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy -= 400 * self.size * dt
        self.life -= dt


class ColorSwitchGame(Widget):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # ---- save data ----
        app = App.get_running_app()
        folder = app.user_data_dir if app else os.path.dirname(os.path.abspath(__file__))
        try:
            os.makedirs(folder, exist_ok=True)
        except Exception:
            pass
        self.store = JsonStore(os.path.join(folder, "game_data.json"))
        self.best_score = 0
        self.last_score = 0
        self.games_played = 0
        self.load_high_scores()

        self.texts = TextCache()
        self.settings = GameSettings(self.store)
        self.dashboard = Dashboard(self.texts)
        self.settings_screen = SettingsScreen(self.texts, self.settings)
        self.home_btn_rect = None
        self.trail = Trail()
        self.stage_banner = StageBanner(self.texts)
        self.screen_flash = ScreenFlash()
        self.stage_name = ""
        self.ads = AdsManager(self.store)
        self.settings_screen.ads = self.ads
        self.wallet = Wallet(self.store)
        self.store_screen = StoreScreen(self.texts, self.wallet)
        self.iap = IAPManager(self.wallet)
        self.coin_shop_screen = CoinShopScreen(self.texts, self.wallet, self.iap)
        self.daily_reward_state = DailyRewardState(self.store, self.wallet)
        self.daily_reward_screen = DailyRewardScreen(self.texts, self.daily_reward_state)
        self.leaderboard = LeaderboardManager()
        self.leaderboard_screen = LeaderboardScreen(self.texts, self.leaderboard)
        self.phone_auth = PhoneAuthManager()
        self.login_screen = LoginScreen(self.texts, self.leaderboard, self.phone_auth)
        self.leaderboard.refresh_top_scores()
        self.continue_used = False
        self.watching_ad = False
        self.game_counted = False
        self.death_obstacle = None
        self.continue_btn_rect = None
        self.shield_timer = 0
        self.coins_awarded_amount = 0
        self.anim_t = 0
        self.load_sounds()

        self.play_btn_rect = None
        self.pause_btn_rect = None
        self.resume_btn_rect = None
        self.game_over_time = 0

        self.reset()

        Window.bind(on_key_down=self._on_key_down)
        Clock.schedule_interval(self.update, 1 / 60.0)

    # --------------------------------------------------------
    # SCALE (so the game looks the same on every phone)
    # --------------------------------------------------------
    def update_scale(self):
        self.S = max(0.5, min(Window.width / 400.0, Window.height / 700.0))
        S = self.S
        self.gravity = BASE_GRAVITY * S
        self.jump = BASE_JUMP * S
        self.ball_r = BASE_BALL_RADIUS * S
        self.ring_r = BASE_RING_RADIUS * S
        self.ring_w = BASE_RING_WIDTH * S
        self.gap = BASE_GAP * S
        self.first_y = BASE_FIRST_Y * S
        self.start_y = BASE_START_Y * S
        self.star_r = BASE_STAR_RADIUS * S
        self.switch_dist = self.gap / 2

    # --------------------------------------------------------
    # SCORES
    # --------------------------------------------------------
    def load_high_scores(self):
        try:
            if self.store.exists("scores"):
                data = self.store.get("scores")
                self.best_score = int(data.get("best_score", 0))
                self.last_score = int(data.get("last_score", 0))
                self.games_played = int(data.get("games_played", 0))
        except Exception:
            self.best_score = 0
            self.last_score = 0

    def save_scores(self):
        self.last_score = self.score
        self.leaderboard.submit_score(self.score)
        delta_coins = self.score - self.coins_awarded_amount
        if delta_coins > 0:
            self.wallet.add_coins(delta_coins)
            self.coins_awarded_amount = self.score
        if not self.game_counted:
            self.games_played += 1
            self.game_counted = True
        if self.score > self.best_score:
            self.best_score = self.score
        try:
            self.store.put("scores", best_score=self.best_score,
                           last_score=self.last_score,
                           games_played=self.games_played)
        except Exception:
            pass

    # --------------------------------------------------------
    # SOUND (optional - game works without the files)
    # --------------------------------------------------------
    def load_sounds(self):
        def load(name):
            path = os.path.join(ASSETS_SOUND_DIR, name)
            if not os.path.exists(path):
                return None
            try:
                return SoundLoader.load(path)
            except Exception:
                return None

        self.snd_jump = load("jump.wav")
        self.snd_pass = load("pass.wav")
        self.snd_star = load("star.wav")
        self.snd_gameover = load("gameover.wav")
        self.snd_click = load("click.wav")

    def play_sound(self, sound):
        if sound is None or not self.settings.sound_on:
            return
        try:
            sound.stop()
            sound.play()
        except Exception:
            pass

    # --------------------------------------------------------
    # RESET
    # --------------------------------------------------------
    def reset(self):
        self.update_scale()

        self.state = "MENU"      # MENU, READY, PLAYING, PAUSED, GAME_OVER
        self.score = 0

        self.ball_x = Window.width / 2
        self.ball_world_y = self.start_y
        self.ball_vy = 0
        self.ball_color_idx = random.randrange(4)

        self.camera_y = 0
        self.particles = []
        self.obstacles = []
        self.switchers = []

        self.trail.clear()
        self.continue_used = False
        self.watching_ad = False
        self.game_counted = False
        self.death_obstacle = None
        self.shield_timer = 0
        self.coins_awarded_amount = 0
        name, kinds, speed, drift_amp, narrow_mult, combo = stage_for_score(0)
        self.stage_name = name

        y = self.first_y
        for i in range(6):
            self.obstacles.append(
                Obstacle(y, "classic", speed, drift_amp, narrow_mult))
            if i < 5:
                self.switchers.append(ColorSwitcher(y + self.switch_dist))
            y += self.gap

    def go_home(self):
        self.play_sound(self.snd_click)
        self.reset()   # reset() returns to the MENU state
        self.leaderboard.refresh_top_scores()

    def start_game(self):
        self.reset()
        self.state = "READY"     # ball waits until first tap

    # --------------------------------------------------------
    # INPUT
    # --------------------------------------------------------
    def on_touch_down(self, touch):
        self.handle_input(touch.x, touch.y)
        return True

    def _on_key_down(self, window, key, *args):
        if key == 32:  # SPACE
            self.handle_input(None, None, is_key=True)
            return True
        if key == 114 and self.state == "GAME_OVER":  # R
            self.start_game()
            return True
        if key == 27:  # ESC / Android back
            if self.state == "SETTINGS":
                self.state = "MENU"
                return True
            if self.state in ("PLAYING", "READY"):
                self.state = "PAUSED"
                return True
            if self.state == "PAUSED":
                self.state = "PLAYING"
                return True
            return False  # in menu: allow normal exit
        return False

    def pause_if_playing(self):
        if self.state in ("PLAYING", "READY"):
            self.state = "PAUSED"

    @staticmethod
    def _point_inside(rect, x, y):
        if not rect or x is None or y is None:
            return False
        rx, ry, rw, rh = rect
        return rx <= x <= rx + rw and ry <= y <= ry + rh

    def handle_input(self, x, y, is_key=False):
        if self.state == "MENU":
            action = "play" if is_key else self.dashboard.hit(x, y)
            if action == "play":
                self.play_sound(self.snd_click)
                self.start_game()
            elif action == "settings":
                self.play_sound(self.snd_click)
                self.state = "SETTINGS"
            elif action == "store":
                self.play_sound(self.snd_click)
                self.state = "STORE"
            elif action == "leaderboard":
                self.play_sound(self.snd_click)
                self.leaderboard_screen.on_enter()
                self.state = "LEADERBOARD"
            elif action == "daily_reward":
                self.play_sound(self.snd_click)
                self.state = "DAILY_REWARD"
            elif action == "profile":
                self.play_sound(self.snd_click)
                self.login_screen.on_enter()
                self.state = "LOGIN"
            elif action == "remove_ads":
                self.play_sound(self.snd_click)
                self.state = "SETTINGS"

        elif self.state == "SETTINGS":
            if not is_key and self.settings_screen.handle_touch(x, y) == "back":
                self.state = "MENU"

        elif self.state == "STORE":
            if not is_key:
                result = self.store_screen.handle_touch(x, y)
                if result == "back":
                    self.state = "MENU"
                elif result == "get_coins":
                    self.play_sound(self.snd_click)
                    self.state = "COIN_SHOP"

        elif self.state == "COIN_SHOP":
            if not is_key and self.coin_shop_screen.handle_touch(x, y) == "back":
                self.state = "STORE"

        elif self.state == "DAILY_REWARD":
            if not is_key:
                if self.daily_reward_screen.handle_touch(x, y) == "back":
                    self.state = "MENU"

        elif self.state == "LEADERBOARD":
            if not is_key and self.leaderboard_screen.handle_touch(x, y) == "back":
                self.state = "MENU"

        elif self.state == "LOGIN":
            if not is_key and self.login_screen.handle_touch(x, y) == "back":
                self.state = "MENU"


        elif self.state in ("READY", "PLAYING"):
            if not is_key and self._point_inside(self.pause_btn_rect, x, y):
                self.state = "PAUSED"
                self.play_sound(self.snd_click)
                return
            self.state = "PLAYING"
            self.ball_vy = self.jump
            self.play_sound(self.snd_jump)

        elif self.state == "PAUSED":
            if not is_key and self._point_inside(self.home_btn_rect, x, y):
                self.go_home()
            elif is_key or self._point_inside(self.resume_btn_rect, x, y):
                self.state = "PLAYING"
                self.play_sound(self.snd_click)

        elif self.state == "GAME_OVER":
            if self.watching_ad:
                return   # ignore taps while the ad flow is in progress
            # small delay so the last jump-tap doesn't restart instantly
            waited = Clock.get_time() - self.game_over_time > 0.6
            if not is_key and self._point_inside(self.continue_btn_rect, x, y) \
                    and self.can_offer_continue():
                self.watch_ad_to_continue()
            elif waited and not is_key and self._point_inside(self.home_btn_rect, x, y):
                self.go_home()
            elif waited:
                self.play_sound(self.snd_click)
                self.start_game()

    # --------------------------------------------------------
    # UPDATE LOOP
    # --------------------------------------------------------
    def update(self, dt):
        dt = min(max(dt, 0), 1 / 30.0)
        self.ball_x = Window.width / 2
        self.ads.update(dt)
        self.iap.update(dt)
        self.leaderboard.update(dt)
        self.phone_auth.update(dt)
        self.daily_reward_screen.update(dt)
        self.anim_t += dt
        self.store_screen.update(dt)

        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]

        if self.state in ("READY", "PAUSED", "GAME_OVER", "MENU", "SETTINGS",
                          "STORE", "COIN_SHOP", "DAILY_REWARD", "LEADERBOARD",
                          "LOGIN"):
            self.dashboard.update(dt)
            # rings keep turning in READY so the game looks alive
            if self.state == "READY":
                for o in self.obstacles:
                    o.update(dt)
            self.stage_banner.update(dt)
            self.screen_flash.update(dt)
            self.draw()
            return

        # ---------------- PLAYING ----------------
        prev_y = self.ball_world_y
        if self.shield_timer > 0:
            self.shield_timer = max(0, self.shield_timer - dt)
        self.ball_vy += self.gravity * dt
        self.ball_world_y += self.ball_vy * dt

        for o in self.obstacles:
            o.update(dt)

        self.stage_banner.update(dt)
        self.screen_flash.update(dt)

        # camera only moves up
        target = max(0, self.ball_world_y - Window.height * 0.40)
        if target > self.camera_y:
            self.camera_y += (target - self.camera_y) * min(1, dt * 8)

        ball_screen_y = self.ball_world_y - self.camera_y
        self.trail.push(self.ball_x, ball_screen_y)

        if ball_screen_y < -self.ball_r * 2:
            self.trigger_game_over()
            self.draw()
            return

        # ring collision
        for o in self.obstacles:
            if not self.check_obstacle_collision(o):
                self.trigger_game_over()
                self.draw()
                return

        # stars
        for o in self.obstacles:
            self.check_star(o)

        # colour switchers
        for sw in self.switchers:
            self.check_switcher(sw)

        self.recycle_obstacles()
        self.draw()

    # --------------------------------------------------------
    # COLLISIONS
    # --------------------------------------------------------
    def check_obstacle_collision(self, obstacle):
        """Returns False if the ball hits a wrong-coloured part of the ring."""
        if self.shield_timer > 0:
            return True   # shielded -- any colour passes safely
        obstacle_cx = obstacle.center_x(Window.width / 2)
        dx = self.ball_x - obstacle_cx
        dy = self.ball_world_y - obstacle.world_y
        distance = math.sqrt(dx * dx + dy * dy)

        touch_range = (self.ring_w * obstacle.thickness_mult) / 2 + self.ball_r * 0.75
        if abs(distance - self.ring_r) > touch_range:
            return True   # not touching the ring

        # atan2 = counter-clockwise from the right.
        # Kivy arcs = clockwise from the top.  Convert:
        math_angle = math.degrees(math.atan2(dy, dx))
        kivy_angle = (90 - math_angle) % 360

        ring_color = obstacle.get_color_at_angle(kivy_angle)
        return ring_color == self.ball_color_idx

    def check_star(self, obstacle):
        if obstacle.star_collected:
            return
        obstacle_cx = obstacle.center_x(Window.width / 2)
        dx = self.ball_x - obstacle_cx
        dy = self.ball_world_y - obstacle.world_y
        if math.sqrt(dx * dx + dy * dy) < self.ball_r + self.star_r * 0.6:
            obstacle.star_collected = True
            self.score += 1
            self.play_sound(self.snd_star)
            self.spawn_particles(self.ball_x, obstacle.world_y - self.camera_y,
                                 (1, 1, 1, 1))
            self.check_stage_up()

    def check_switcher(self, sw):
        if sw.collected:
            return
        if abs(self.ball_world_y - sw.world_y) < self.ball_r + 14 * self.S:
            sw.collected = True
            choices = [i for i in range(4) if i != self.ball_color_idx]
            self.ball_color_idx = random.choice(choices)
            self.play_sound(self.snd_pass)
            self.spawn_particles(self.ball_x, sw.world_y - self.camera_y,
                                 COLORS[self.ball_color_idx])

    # --------------------------------------------------------
    # ENDLESS WORLD
    # --------------------------------------------------------
    def recycle_obstacles(self):
        lowest = min(self.obstacles, key=lambda o: o.world_y)
        if lowest.world_y - self.camera_y < -self.ring_r * 2:
            self.obstacles.remove(lowest)
            highest_y = max(o.world_y for o in self.obstacles)
            new_y = highest_y + self.gap

            name, kinds, speed, drift_amp, narrow_mult, combo_chance = \
                stage_for_score(self.score)

            kind = random.choice(kinds)
            self.obstacles.append(
                Obstacle(new_y, kind, speed, drift_amp, narrow_mult))
            self.switchers.append(ColorSwitcher(new_y - self.switch_dist))

            # occasional combo: a second ring close behind the first, at
            # high score, forcing a quick colour-switch reaction
            if random.random() < combo_chance:
                combo_y = new_y + self.gap * 0.55
                combo_kind = random.choice(kinds)
                self.obstacles.append(
                    Obstacle(combo_y, combo_kind, speed, drift_amp, narrow_mult))
                self.switchers.append(
                    ColorSwitcher(combo_y - self.gap * 0.27))

        self.switchers = [s for s in self.switchers
                          if s.world_y > self.camera_y - 400 * self.S]

    def check_stage_up(self):
        name, *_ = stage_for_score(self.score)
        if name != self.stage_name:
            self.stage_name = name
            self.stage_banner.show(name)
            self.screen_flash.trigger(COLORS[self.ball_color_idx][:3], 0.4)
            self.spawn_particles(self.ball_x, Window.height * 0.5,
                                 COLORS[self.ball_color_idx])
            self.play_sound(self.snd_star)

    def spawn_particles(self, x, y, color):
        for _ in range(16):
            self.particles.append(Particle(x, y, color, self.S))

    def trigger_game_over(self):
        if self.state == "GAME_OVER":
            return
        self.play_sound(self.snd_gameover)
        self.save_scores()
        self.spawn_particles(self.ball_x, self.ball_world_y - self.camera_y,
                             COLORS[self.ball_color_idx])
        if self.obstacles:
            self.death_obstacle = min(
                self.obstacles, key=lambda o: abs(o.world_y - self.ball_world_y))
        self.game_over_time = Clock.get_time()
        self.state = "GAME_OVER"

    # --------------------------------------------------------
    # WATCH AD TO CONTINUE
    # --------------------------------------------------------
    def can_offer_continue(self):
        return (not self.continue_used and not self.watching_ad
                and self.death_obstacle is not None
                and self.ads.rewarded_ad_ready())

    def watch_ad_to_continue(self):
        if not self.can_offer_continue():
            return
        self.watching_ad = True
        self.play_sound(self.snd_click)
        self.ads.show_rewarded_ad(self._on_continue_ad_result)

    def _on_continue_ad_result(self, earned):
        self.watching_ad = False
        if not earned or self.death_obstacle is None:
            return   # ad skipped/failed -- stay on the game-over screen

        self.continue_used = True
        self.shield_timer = 4.0
        obstacle = self.death_obstacle
        self.death_obstacle = None

        # drop the ball back in just below the ring that beat it, with a
        # fresh run-up at the same colour it already had
        self.ball_world_y = obstacle.world_y - self.ring_r - self.ball_r * 5
        self.ball_vy = self.jump
        self.particles = []
        self.spawn_particles(self.ball_x, self.ball_world_y - self.camera_y,
                             COLORS[self.ball_color_idx])
        self.state = "PLAYING"

    # --------------------------------------------------------
    # DRAWING
    # --------------------------------------------------------
    def draw(self):
        self.canvas.clear()
        S = self.S
        cx = Window.width / 2

        with self.canvas:
            Color(0.06, 0.06, 0.08, 1)
            Rectangle(pos=(0, 0), size=Window.size)

            if self.state == "MENU":
                logged_in = self.leaderboard.signed_in or self.phone_auth.is_signed_in()
                self.dashboard.draw(self.best_score, self.last_score,
                                    self.games_played, self.wallet.coins,
                                    self.ads.ads_removed, self.leaderboard.top_scores,
                                    logged_in)
                return
            if self.state == "SETTINGS":
                self.settings_screen.draw()
                return
            if self.state == "STORE":
                self.store_screen.draw()
                return
            if self.state == "COIN_SHOP":
                self.coin_shop_screen.draw()
                return
            if self.state == "DAILY_REWARD":
                self.daily_reward_screen.draw()
                return
            if self.state == "LEADERBOARD":
                self.leaderboard_screen.draw()
                return
            if self.state == "LOGIN":
                self.login_screen.draw()
                return

            # rings + stars (each obstacle draws its own kind of animation)
            for o in self.obstacles:
                sy = o.world_y - self.camera_y
                if -self.ring_r * 2 < sy < Window.height + self.ring_r * 2:
                    ring_cx = o.draw(cx, sy, self.ring_r, self.ring_w, S)
                    if not o.star_collected:
                        self._draw_star(ring_cx, sy)

            # switchers
            for sw in self.switchers:
                sy = sw.world_y - self.camera_y
                if not sw.collected and -60 < sy < Window.height + 60:
                    self._draw_switcher(cx, sy)

            # particles
            for p in self.particles:
                Color(*p.color)
                r = 7 * S * max(p.life, 0) / 0.5
                Ellipse(pos=(p.x - r / 2, p.y - r / 2), size=(r, r))

            # ball trail + glow + ball (skinned) + shield
            by = self.ball_world_y - self.camera_y
            ball_color = COLORS[self.ball_color_idx]
            if self.state == "PLAYING":
                self.trail.draw(ball_color, self.ball_r * 1.6)
            draw_glow(self.ball_x, by, self.ball_r, ball_color, layers=3)
            draw_ball(self.wallet.selected, self.ball_x, by, self.ball_r,
                     ball_color, S, self.anim_t)
            if self.shield_timer > 0:
                self._draw_shield(self.ball_x, by)

            # score + coins + stage name
            self._draw_text(str(self.score), 50 * S, Window.height - 55 * S, 44)
            self._draw_text("%d" % self.wallet.coins, 50 * S,
                            Window.height - 85 * S, 15)
            if self.state in ("READY", "PLAYING"):
                self._draw_text(self.stage_name, cx, Window.height - 30 * S, 14)

            if self.state == "READY":
                self._draw_text("TAP TO JUMP", cx, Window.height * 0.18, 26)

            if self.state in ("READY", "PLAYING", "PAUSED"):
                self._draw_pause_button()

            if self.state == "PAUSED":
                self._draw_paused_overlay()
            elif self.state == "GAME_OVER":
                self._draw_game_over_overlay()


            # transition effects drawn on top of everything
            self.screen_flash.draw(Window.width, Window.height)
            if self.state == "PLAYING":
                self.stage_banner.draw(cx, Window.height * 0.55, S, Window.width)

    def _draw_shield(self, cx, cy):
        # fast blink for the last ~1s so the player knows it's about to end
        blink_fast = self.shield_timer < 1.0
        phase = self.anim_t * (14 if blink_fast else 6)
        if int(phase) % 2 == 0:
            return
        S = self.S
        r = self.ball_r + 8 * S
        Color(1, 1, 1, 0.85)
        Line(circle=(cx, cy, r), width=2.4 * S)
        Color(0.6, 0.95, 1, 0.35)
        Line(circle=(cx, cy, r + 5 * S), width=1.6 * S)

    def _draw_home_button(self, cx, cy):
        S = self.S
        bw, bh = 150 * S, 48 * S
        self.home_btn_rect = (cx - bw / 2, cy - bh / 2, bw, bh)
        Color(*COLORS[2])
        RoundedRectangle(pos=(cx - bw / 2, cy - bh / 2), size=(bw, bh),
                         radius=[bh / 2])
        self._draw_text("HOME", cx, cy, 22)

    def _draw_pause_button(self):
        S = self.S
        radius = 24 * S
        cx = Window.width - 45 * S
        cy = Window.height - 45 * S
        self.pause_btn_rect = (cx - radius, cy - radius, radius * 2, radius * 2)

        Color(1, 1, 1, 0.18)
        Ellipse(pos=(cx - radius, cy - radius), size=(radius * 2, radius * 2))
        Color(1, 1, 1, 1)
        Rectangle(pos=(cx - 8 * S, cy - 10 * S), size=(5 * S, 20 * S))
        Rectangle(pos=(cx + 3 * S, cy - 10 * S), size=(5 * S, 20 * S))

    def _draw_paused_overlay(self):
        S = self.S
        Color(0, 0, 0, 0.65)
        Rectangle(pos=(0, 0), size=Window.size)

        cx = Window.width / 2
        cy = Window.height / 2
        self._draw_text("PAUSED", cx, cy + 80 * S, 42)

        bw = 210 * S
        bh = 65 * S
        bx = cx - bw / 2
        by = cy - bh / 2
        self.resume_btn_rect = (bx, by, bw, bh)

        Color(*COLORS[1])
        RoundedRectangle(pos=(bx, by), size=(bw, bh), radius=[bh / 2])
        self._draw_text("RESUME", cx, cy, 28)
        self._draw_home_button(cx, cy - 75 * S)

    def _draw_game_over_overlay(self):
        S = self.S
        Color(0, 0, 0, 0.55)
        Rectangle(pos=(0, 0), size=Window.size)

        cx = Window.width / 2
        cy = Window.height / 2
        self._draw_text("GAME OVER", cx, cy + 100 * S, 44)
        self._draw_text("SCORE: %d" % self.score, cx, cy + 40 * S, 28)
        self._draw_text("BEST: %d" % self.best_score, cx, cy, 24)

        if self.watching_ad:
            self._draw_text("LOADING AD...", cx, cy - 45 * S, 20)
            self.continue_btn_rect = None
            self._draw_home_button(cx, cy - 170 * S)
            return

        if self.can_offer_continue():
            self._draw_continue_button(cx, cy - 45 * S)
            self._draw_text("TAP BELOW TO RESTART", cx, cy - 115 * S, 16)
            self._draw_home_button(cx, cy - 185 * S)
        else:
            self.continue_btn_rect = None
            self._draw_text("TAP TO RESTART", cx, cy - 70 * S, 22)
            self._draw_home_button(cx, cy - 140 * S)

    def _draw_continue_button(self, cx, cy):
        S = self.S
        bw, bh = 260 * S, 62 * S
        self.continue_btn_rect = (cx - bw / 2, cy - bh / 2, bw, bh)
        Color(*COLORS[1])
        RoundedRectangle(pos=(cx - bw / 2, cy - bh / 2), size=(bw, bh),
                         radius=[bh / 2])
        self._draw_text("\u25b6 WATCH AD TO CONTINUE", cx, cy, 17)

    def _draw_switcher(self, cx, cy):
        for i in range(4):
            Color(*COLORS[i])
            Line(circle=(cx, cy, 14 * self.S, i * 90, (i + 1) * 90),
                 width=6 * self.S, cap='none')

    def _draw_star(self, cx, cy):
        Color(1, 1, 1, 1)
        outer = self.star_r
        inner = outer * 0.45
        verts = [cx, cy, 0, 0]
        for i in range(11):
            r = outer if i % 2 == 0 else inner
            a = math.radians(90 + i * 36)
            verts.extend([cx + r * math.cos(a), cy + r * math.sin(a), 0, 0])
        Mesh(vertices=verts, indices=list(range(12)), mode='triangle_fan')

    def _draw_text(self, text, cx, cy, size):
        px = int(size * (self.S if size < 100 else 1))
        self.texts.draw(text, cx, cy, px)


class ColorSwitchApp(App):
    title = "Colour Switch Game - Endless Fun Game"

    def build(self):
        Window.clearcolor = (0.06, 0.06, 0.08, 1)
        self.game = ColorSwitchGame()
        return self.game

    def on_pause(self):
        self.game.pause_if_playing()
        return True   # allow Android to pause the app

    def on_resume(self):
        pass


if __name__ == "__main__":
    ColorSwitchApp().run()
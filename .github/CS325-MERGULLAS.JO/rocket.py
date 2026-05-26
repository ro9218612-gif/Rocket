import kivy.app
import kivy.uix.widget
import kivy.uix.button
import kivy.graphics
import kivy.clock
import kivy.core.window
import kivy.vector
import kivy.uix.label
import kivy.uix.popup
import kivy.uix.boxlayout
import kivy.uix.textinput
import kivy.uix.screenmanager
import kivy.core.audio
import time
import json
import os

USER_DATA_FILE = "users.json"


# --- DATA PERSISTENCE ---

def load_users():
    if not os.path.exists(USER_DATA_FILE):
        return {}
    with open(USER_DATA_FILE, 'r') as f:
        try:
            return json.load(f)
        except:
            return {}


def save_user(username, password):
    data = load_users()
    data[username] = {"password": password, "high_score": 0}
    with open(USER_DATA_FILE, 'w') as f:
        json.dump(data, f, indent=4)


def update_high_score(username, score):
    data = load_users()
    if username in data:
        if not isinstance(data[username], dict):
            data[username] = {"password": data[username], "high_score": 0}
        current_record = data[username].get("high_score", 0)
        if score > current_record:
            data[username]["high_score"] = score
            with open(USER_DATA_FILE, 'w') as f:
                json.dump(data, f, indent=4)
            return True, score
        return False, current_record
    return False, 0


# --- SCREENS ---

class LoginScreen(kivy.uix.screenmanager.Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = kivy.uix.boxlayout.BoxLayout(orientation='vertical', padding=50, spacing=15)
        layout.add_widget(kivy.uix.label.Label(text="SPACE MINER", font_size='40sp', color=(0, 1, 1, 1)))
        self.username = kivy.uix.textinput.TextInput(hint_text="Username", multiline=False, size_hint_y=None, height=50)
        self.password = kivy.uix.textinput.TextInput(hint_text="Password", password=True, multiline=False,
                                                     size_hint_y=None, height=50)
        layout.add_widget(self.username)
        layout.add_widget(self.password)
        btn_login = kivy.uix.button.Button(text="LOGIN", size_hint_y=None, height=60, background_color=(0, 0.7, 1, 1))
        btn_login.bind(on_press=self.do_login)
        btn_signup = kivy.uix.button.Button(text="CREATE ACCOUNT", size_hint_y=None, height=60)
        btn_signup.bind(on_press=self.go_to_signup)
        btn_how = kivy.uix.button.Button(text="HOW TO PLAY", size_hint_y=None, height=60,
                                         background_color=(0.5, 0.5, 0.5, 1))
        btn_how.bind(on_press=self.show_instructions)
        layout.add_widget(btn_login)
        layout.add_widget(btn_signup)
        layout.add_widget(btn_how)
        self.add_widget(layout)

    def do_login(self, instance):
        users = load_users()
        u, p = self.username.text, self.password.text
        if u in users:
            stored_data = users[u]
            stored_pass = stored_data["password"] if isinstance(stored_data, dict) else stored_data
            if stored_pass == p:
                kivy.app.App.get_running_app().current_user = u
                self.manager.current = 'game'
                return
        self.show_popup("Error", "Invalid credentials")

    def go_to_signup(self, instance):
        self.manager.current = 'signup'

    def show_instructions(self, instance):
        msg = (
            "- Drag to move your ship\n- Avoid enemies and purple bullets\n- Collect blue fuel pods to stay alive\n- Reach Level 4 to face the BOSS\n- Shooting is automatic!")
        self.show_popup("Manual", msg)

    def show_popup(self, title, text):
        content = kivy.uix.boxlayout.BoxLayout(orientation='vertical', padding=10)
        content.add_widget(kivy.uix.label.Label(text=text))
        btn = kivy.uix.button.Button(text="Close", size_hint_y=0.3)
        popup = kivy.uix.popup.Popup(title=title, content=content, size_hint=(0.8, 0.5))
        btn.bind(on_press=popup.dismiss)
        content.add_widget(btn)
        popup.open()


class SignupScreen(kivy.uix.screenmanager.Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = kivy.uix.boxlayout.BoxLayout(orientation='vertical', padding=50, spacing=10)
        layout.add_widget(kivy.uix.label.Label(text="NEW PILOT REGISTRATION", font_size='25sp'))
        self.username = kivy.uix.textinput.TextInput(hint_text="Username", multiline=False, size_hint_y=None, height=50)
        self.password = kivy.uix.textinput.TextInput(hint_text="Password", password=True, multiline=False,
                                                     size_hint_y=None, height=50)
        layout.add_widget(self.username)
        layout.add_widget(self.password)
        btn_create = kivy.uix.button.Button(text="REGISTER", size_hint_y=None, height=60,
                                            background_color=(0, 1, 0.5, 1))
        btn_create.bind(on_press=self.create_account)
        btn_back = kivy.uix.button.Button(text="BACK", size_hint_y=None, height=60)
        btn_back.bind(on_press=self.go_to_login)
        layout.add_widget(btn_create)
        layout.add_widget(btn_back)
        self.add_widget(layout)

    def create_account(self, instance):
        u, p = self.username.text, self.password.text
        if u and p:
            users = load_users()
            if u in users:
                self.show_msg("User already exists!")
            else:
                save_user(u, p)
                self.show_msg("Pilot Registered!")
                self.manager.current = 'login'
        else:
            self.show_msg("Fields cannot be empty")

    def go_to_login(self, instance):
        self.manager.current = 'login'

    def show_msg(self, text):
        popup = kivy.uix.popup.Popup(title='Message', content=kivy.uix.label.Label(text=text), size_hint=(0.6, 0.4))
        popup.open()


class GameScreen(kivy.uix.screenmanager.Screen):
    def on_enter(self):
        self.game_widget.update_user_label()

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.game_widget = SpaceMiner()
        self.add_widget(self.game_widget)


class SpaceMiner(kivy.uix.widget.Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.game_active = False
        self.paused = False  # NEW: Pause state
        self.score, self.level, self.fuel = 0, 1, 100
        self.ship_pos = kivy.vector.Vector(-500, -500)
        self.bullets, self.enemy_bullets, self.enemies, self.fuels, self.stars = [], [], [], [], []
        self.boss = None
        self.boss_health = 0
        self.spawn_counter = 0

        self.shoot_sound = kivy.core.audio.SoundLoader.load("shoot.wav")
        self.explosion_sound = kivy.core.audio.SoundLoader.load("boom.wav")

        with self.canvas.before:
            for i in range(80):
                kivy.graphics.Color(1, 1, 1, 0.6)
                star = kivy.graphics.Ellipse(pos=((i * 137) % 800, (i * 251) % 600), size=(2, 2))
                self.stars.append(star)

        with self.canvas:
            self.flame_color = kivy.graphics.Color(1, 0.7, 0, 0)
            self.flame = kivy.graphics.Ellipse(size=(12, 20))
            self.fin_color = kivy.graphics.Color(0.8, 0.1, 0.1, 0)
            self.fin_l = kivy.graphics.Triangle(points=[0, 0, 0, 0, 0, 0])
            self.fin_r = kivy.graphics.Triangle(points=[0, 0, 0, 0, 0, 0])
            self.body_color = kivy.graphics.Color(0.9, 0.9, 0.9, 0)
            self.body = kivy.graphics.Ellipse(size=(24, 45))
            self.nose_color = kivy.graphics.Color(0.8, 0.1, 0.1, 0)
            self.nose = kivy.graphics.Ellipse(size=(24, 25))
            self.win_color = kivy.graphics.Color(0.2, 0.6, 1, 0)
            self.window = kivy.graphics.Ellipse(size=(10, 10))

        self.user_label = kivy.uix.label.Label(text="Pilot: ---", pos=(70, 560), font_size='14sp', color=(0, 1, 1, 1))
        self.add_widget(self.user_label)
        self.hud = kivy.uix.label.Label(text="SPACE MINER", pos=(350, 400), font_size='40sp', halign='center')
        self.add_widget(self.hud)
        self.fuel_label = kivy.uix.label.Label(text="", pos=(350, 520), font_size='16sp')
        self.add_widget(self.fuel_label)

        with self.canvas.after:
            self.fuel_bg_color = kivy.graphics.Color(0.2, 0.2, 0.2, 0)
            self.fuel_bg = kivy.graphics.Rectangle(pos=(300, 500), size=(200, 10))
            self.fuel_color = kivy.graphics.Color(0, 1, 0, 0)
            self.fuel_bar = kivy.graphics.Rectangle(pos=(300, 500), size=(200, 10))

        self.start_btn = kivy.uix.button.Button(text="START MISSION", size=(200, 60), pos=(300, 250))
        self.start_btn.bind(on_press=self.start_game)
        self.add_widget(self.start_btn)

        self.logout_btn = kivy.uix.button.Button(text="LOGOUT", size=(100, 40), pos=(680, 20),
                                                 background_color=(0.8, 0.2, 0.2, 1))
        self.logout_btn.bind(on_press=self.do_logout)
        self.add_widget(self.logout_btn)

        # NEW: Pause/Resume Button
        self.pause_btn = kivy.uix.button.Button(text="PAUSE", size=(100, 40), pos=(20, 20), opacity=0, disabled=True)
        self.pause_btn.bind(on_press=self.toggle_pause)
        self.add_widget(self.pause_btn)

        kivy.clock.Clock.schedule_interval(self.update, 1 / 60)
        kivy.clock.Clock.schedule_interval(self.spawn_enemy, 1.8)
        kivy.clock.Clock.schedule_interval(self.spawn_fuel, 5.0)
        kivy.clock.Clock.schedule_interval(self.auto_shoot, 0.4)
        kivy.clock.Clock.schedule_interval(self.enemy_attack, 1.5)

    def update_user_label(self):
        user = kivy.app.App.get_running_app().current_user
        users = load_users()
        user_data = users.get(user, {})
        best = user_data.get("high_score", 0) if isinstance(user_data, dict) else 0
        self.user_label.text = f"Pilot: {user} | Best: {best}"

    def do_logout(self, instance):
        self.game_active = False
        kivy.app.App.get_running_app().root.current = 'login'

    def toggle_pause(self, instance):
        if not self.game_active: return
        self.paused = not self.paused
        self.pause_btn.text = "CONTINUE" if self.paused else "PAUSE"
        if self.paused:
            self.hud.text = "SYSTEMS PAUSED"
            self.hud.font_size = '40sp'
            self.hud.pos = (350, 300)
        else:
            self.hud.font_size = '20sp'
            self.hud.pos = (350, 550)

    def start_game(self, instance):
        self.reset_game()
        self.game_active = True
        self.paused = False
        self.pause_btn.text = "PAUSE"
        self.pause_btn.opacity = 1
        self.pause_btn.disabled = False
        self.remove_widget(self.start_btn)
        self.remove_widget(self.logout_btn)
        self.hud.font_size, self.hud.pos = '20sp', (350, 550)
        self.fuel_bg_color.a = self.fuel_color.a = 1

    def reset_game(self):
        for obj in self.bullets + self.enemy_bullets + self.enemies + self.fuels:
            if obj.parent: self.remove_widget(obj)
        if self.boss and self.boss.parent:
            self.remove_widget(self.boss)
            self.boss = None
        self.bullets, self.enemy_bullets, self.enemies, self.fuels = [], [], [], []
        self.score, self.fuel, self.level = 0, 100, 1
        self.spawn_counter = 0
        self.ship_pos = kivy.vector.Vector(400, 100)
        self.set_ship_alpha(1)
        self.update_user_label()

    def set_ship_alpha(self, a):
        self.body_color.a = self.nose_color.a = self.fin_color.a = self.win_color.a = self.flame_color.a = a
        if a == 0:
            self.fin_l.points = [-100, -100, -100, -100, -100, -100]
            self.fin_r.points = [-100, -100, -100, -100, -100, -100]

    def update_ship(self):
        sx, sy = self.ship_pos.x, self.ship_pos.y
        self.body.pos, self.nose.pos, self.window.pos = (sx - 12, sy - 15), (sx - 12, sy + 5), (sx - 5, sy + 8)
        self.fin_l.points = [sx - 12, sy, sx - 22, sy - 20, sx - 12, sy - 10]
        self.fin_r.points = [sx + 12, sy, sx + 22, sy - 20, sx + 12, sy - 10]
        f_h = 15 + (time.time() * 100 % 15)
        self.flame.size, self.flame.pos = (10, f_h), (sx - 5, sy - 20 - (f_h / 2))

    def auto_shoot(self, dt):
        if self.game_active and not self.paused: self.shoot()

    def shoot(self):
        bullet = kivy.uix.widget.Widget(size=(6, 15), pos=(self.ship_pos.x - 3, self.ship_pos.y + 20))
        with bullet.canvas:
            kivy.graphics.Color(1, 1, 0, 1)
            bullet.rect = kivy.graphics.Rectangle(pos=bullet.pos, size=bullet.size)
        bullet.vel = 12
        self.bullets.append(bullet)
        self.add_widget(bullet)
        if self.shoot_sound: self.shoot_sound.play()

    def spawn_enemy(self, dt):
        if not self.game_active or self.paused or self.boss: return
        self.spawn_counter += 1
        x = (self.spawn_counter * 150) % 750
        enemy = kivy.uix.widget.Widget(size=(40, 40), pos=(x, 600))
        with enemy.canvas:
            kivy.graphics.Color(0.4, 0.4, 0.45, 1)
            enemy.hull = kivy.graphics.Ellipse(pos=enemy.pos, size=(40, 30))
            kivy.graphics.Color(1, 0, 0, 1)
            enemy.core = kivy.graphics.Ellipse(pos=(x + 12, 605), size=(16, 16))
            kivy.graphics.Color(0.2, 0.2, 0.2, 1)
            enemy.w_l, enemy.w_r = kivy.graphics.Triangle(points=[0, 0, 0, 0, 0, 0]), kivy.graphics.Triangle(
                points=[0, 0, 0, 0, 0, 0])
        enemy.vel = -3 - (self.level * 0.3)
        self.enemies.append(enemy)
        self.add_widget(enemy)

    def spawn_boss(self):
        if self.boss: return
        self.boss = kivy.uix.widget.Widget(size=(150, 80), pos=(325, 650))
        self.boss_max_health = 30
        self.boss_health = 30
        with self.boss.canvas:
            kivy.graphics.Color(0.2, 0.2, 0.25, 1)
            self.boss.hull = kivy.graphics.Rectangle(pos=self.boss.pos, size=self.boss.size)
            kivy.graphics.Color(0.8, 0, 0, 1)
            self.boss.eye = kivy.graphics.Ellipse(pos=(375, 670), size=(50, 20))
            kivy.graphics.Color(1, 0, 0, 1)
            self.boss.health_bar = kivy.graphics.Rectangle(pos=(self.boss.x, self.boss.y + 90), size=(150, 5))
        self.add_widget(self.boss)

    def enemy_attack(self, dt):
        if not self.game_active or self.paused: return
        if self.level >= 2:
            for i, e in enumerate(self.enemies):
                if i % 2 == 0: self.fire_enemy_bullet(e.pos[0] + 15, e.pos[1])
        if self.boss:
            for i in range(-2, 3): self.fire_enemy_bullet(self.boss.pos[0] + 75, self.boss.pos[1], dx=i * 2.5)

    def fire_enemy_bullet(self, x, y, dx=0):
        eb = kivy.uix.widget.Widget(size=(10, 10), pos=(x, y))
        with eb.canvas:
            kivy.graphics.Color(0.7, 0, 1, 1)
            eb.rect = kivy.graphics.Ellipse(pos=eb.pos, size=eb.size)
        eb.vel_y = -6
        eb.vel_x = dx
        self.enemy_bullets.append(eb)
        self.add_widget(eb)

    def spawn_fuel(self, dt):
        if not self.game_active or self.paused: return
        x = (len(self.fuels) * 200) % 700
        f = kivy.uix.widget.Widget(size=(25, 25), pos=(x, 600))
        with f.canvas:
            kivy.graphics.Color(0, 1, 1, 1)
            f.rect = kivy.graphics.Ellipse(pos=f.pos, size=f.size)
        self.fuels.append(f)
        self.add_widget(f)

    def explode(self, pos):
        if self.explosion_sound: self.explosion_sound.play()
        with self.canvas:
            kivy.graphics.Color(1, 0.5, 0, 1)
            exp = kivy.graphics.Ellipse(pos=(pos[0] - 20, pos[1] - 20), size=(40, 40))

        def anim(dt):
            exp.size = (exp.size[0] + 8, exp.size[1] + 8)
            exp.pos = (exp.pos[0] - 4, exp.pos[1] - 4)
            if exp.size[0] > 80:
                self.canvas.remove(exp)
                return False

        kivy.clock.Clock.schedule_interval(anim, 0.04)

    def update(self, dt):
        # Stars move even during pause for visual effect
        for s in self.stars: s.pos = (s.pos[0], (s.pos[1] - 1) % 600)

        if not self.game_active or self.paused: return

        self.update_ship()
        self.fuel -= 0.1
        self.level = 1 + (self.score // 800)

        if self.level >= 4 and not self.boss: self.spawn_boss()

        for b in self.bullets[:]:
            b.y += b.vel;
            b.rect.pos = b.pos
            if b.y > 600: self.remove_widget(b); self.bullets.remove(b)

        for eb in self.enemy_bullets[:]:
            eb.y += eb.vel_y;
            eb.x += eb.vel_x;
            eb.rect.pos = eb.pos
            if eb.y < 0:
                self.remove_widget(eb); self.enemy_bullets.remove(eb)
            elif kivy.vector.Vector(eb.pos).distance(self.ship_pos) < 25:
                self.game_over()

        if self.boss:
            if self.boss.y > 450: self.boss.y -= 1
            self.boss.x += (self.ship_pos.x - (self.boss.x + 75)) * 0.02
            self.boss.hull.pos, self.boss.eye.pos = self.boss.pos, (self.boss.x + 50, self.boss.y + 30)
            self.boss.health_bar.pos = (self.boss.x, self.boss.y + 90)
            self.boss.health_bar.size = ((self.boss_health / self.boss_max_health) * 150, 5)
            for b in self.bullets[:]:
                if self.boss.collide_widget(b):
                    self.boss_health -= 1;
                    self.remove_widget(b)
                    if b in self.bullets: self.bullets.remove(b)
                    if self.boss_health <= 0:
                        self.explode(self.boss.pos);
                        self.score += 2000
                        self.remove_widget(self.boss);
                        self.boss = None

        for e in self.enemies[:]:
            e.y += e.vel;
            ex, ey = e.pos
            e.hull.pos, e.core.pos = (ex, ey), (ex + 12, ey + 7)
            e.w_l.points = [ex, ey + 15, ex - 10, ey + 35, ex + 10, ey + 25]
            e.w_r.points = [ex + 40, ey + 15, ex + 50, ey + 35, ex + 30, ey + 25]
            if kivy.vector.Vector(e.pos).distance(self.ship_pos) < 40: self.game_over()
            for b in self.bullets[:]:
                if kivy.vector.Vector(e.pos).distance(b.pos) < 35:
                    self.explode(e.pos);
                    self.score += 50
                    if e in self.enemies: self.remove_widget(e); self.enemies.remove(e)
                    if b in self.bullets: self.remove_widget(b); self.bullets.remove(b)
            if e.y < -50: self.remove_widget(e); self.enemies.remove(e)

        for f in self.fuels[:]:
            f.y -= 3;
            f.rect.pos = f.pos
            if kivy.vector.Vector(f.pos).distance(self.ship_pos) < 40:
                self.fuel = min(100, self.fuel + 40);
                self.remove_widget(f);
                self.fuels.remove(f)

        boss_tag = " [BOSS ACTIVE]" if self.boss else ""
        self.hud.text = f"Level: {self.level} | Score: {self.score}{boss_tag}"
        self.fuel_bar.size = (self.fuel * 2, 10)
        self.fuel_label.text = f"FUEL: {int(self.fuel)}%"
        if self.fuel <= 0: self.game_over()

    def game_over(self):
        if not self.game_active: return
        self.game_active = False
        self.paused = False
        self.pause_btn.opacity = 0
        self.pause_btn.disabled = True

        user = kivy.app.App.get_running_app().current_user
        new_record, best = update_high_score(user, self.score)
        self.set_ship_alpha(0)
        self.ship_pos = kivy.vector.Vector(-500, -500)
        self.fuel_bg_color.a = self.fuel_color.a = 0
        self.fuel_label.text = ""
        self.hud.font_size, self.hud.pos = '30sp', (350, 380)
        msg = f"MISSION FAILED\nScore: {self.score}"
        if new_record:
            msg += "\nNEW HIGH SCORE!"
        else:
            msg += f"\nPersonal Best: {best}"
        self.hud.text = msg
        self.start_btn.text = "RETRY MISSION"
        self.add_widget(self.start_btn)
        self.add_widget(self.logout_btn)
        self.update_user_label()

    def on_touch_move(self, touch):
        if self.game_active and not self.paused:
            self.ship_pos.x += (touch.x - self.ship_pos.x) * 0.3
            self.ship_pos.y += (touch.y - self.ship_pos.y) * 0.3
        return True


class SpaceMinerApp(kivy.app.App):
    current_user = ""

    def build(self):
        kivy.core.window.Window.clearcolor = (0, 0, 0.05, 1)
        sm = kivy.uix.screenmanager.ScreenManager()
        sm.add_widget(LoginScreen(name='login'))
        sm.add_widget(SignupScreen(name='signup'))
        sm.add_widget(GameScreen(name='game'))
        return sm


if __name__ == "__main__":
    SpaceMinerApp().run()
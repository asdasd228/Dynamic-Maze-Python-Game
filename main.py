"""Dynamic Maze — Kivy desktop game (restored as a NEW implementation)."""
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.properties import NumericProperty, ObjectProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from maze import Maze

Window.size = (440, 720)
Window.clearcolor = (0.045, 0.065, 0.11, 1)


def label(text, size=17, height=42):
    return Label(text=text, font_size=dp(size), size_hint_y=None, height=dp(height),
                 color=(0.89, 0.94, 1, 1), halign='center', markup=True)


def button(text, callback, color=(0.12, 0.42, 0.72, 1)):
    item = Button(text=text, size_hint_y=None, height=dp(49), font_size=dp(16),
                  background_normal='', background_color=color)
    item.bind(on_release=callback)
    return item


class GameWidget(Widget):
    maze = ObjectProperty(None, allownone=True)
    player = ObjectProperty((1, 1))
    show_hint = ObjectProperty(False)

    def redraw(self, *args):
        if self.maze is None:
            return
        self.canvas.clear()
        size = min(self.width / self.maze.width, self.height / self.maze.height)
        origin_x = self.x + (self.width - size * self.maze.width) / 2
        origin_y = self.y + (self.height - size * self.maze.height) / 2
        with self.canvas:
            Color(.075, .12, .19, 1)
            RoundedRectangle(pos=(origin_x, origin_y), size=(size * self.maze.width, size * self.maze.height), radius=[dp(8)])
            for y, row in enumerate(self.maze.grid):
                for x, val in enumerate(row):
                    if val:
                        Color(.18, .27, .42, 1)
                    else:
                        Color(.095, .155, .25, 1)
                    Rectangle(pos=(origin_x+x*size, origin_y+(self.maze.height-1-y)*size), size=(size+0.25, size+0.25))
            if self.show_hint:
                for x, y in self.maze.find_shortest_path(self.player):
                    Color(.20, .70, .83, .55)
                    Rectangle(pos=(origin_x+(x+.34)*size, origin_y+(self.maze.height-y-1+.34)*size), size=(size*.32, size*.32))
            for point, tint in ((self.maze.end, (.19, .85, .55, 1)), (self.player, (1, .77, .23, 1))):
                Color(*tint)
                x, y = point
                RoundedRectangle(pos=(origin_x+(x+.1)*size, origin_y+(self.maze.height-1-y+.1)*size),
                                 size=(size*.8, size*.8), radius=[size*.2])


class ArrowButton(Button):
    pass


class AuthScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical', spacing=dp(12), padding=dp(30))
        root.add_widget(Widget(size_hint_y=.25))
        root.add_widget(label('[b]DYNAMIC MAZE[/b]', 34, 70))
        root.add_widget(label('Лабиринт, который меняется на ходу', 15, 44))
        self.username = TextInput(hint_text='Логин', multiline=False, size_hint_y=None, height=dp(49), font_size=dp(17))
        self.password = TextInput(hint_text='Пароль (от 8 символов)', password=True, multiline=False,
                                  size_hint_y=None, height=dp(49), font_size=dp(17))
        root.add_widget(self.username); root.add_widget(self.password)
        root.add_widget(button('ВОЙТИ', lambda *_: self.auth(False)))
        root.add_widget(button('СОЗДАТЬ АККАУНТ', lambda *_: self.auth(True), (.13, .32, .44, 1)))
        root.add_widget(button('ИГРАТЬ БЕЗ АККАУНТА', self.guest, (.25, .26, .34, 1)))
        self.status = label('PostgreSQL необязателен: доступен гостевой режим', 13, 66)
        root.add_widget(self.status)
        root.add_widget(Widget(size_hint_y=.25))
        self.add_widget(root)

    def guest(self, *_):
        self.manager.app.user_id = None
        self.manager.current = 'menu'

    def auth(self, register):
        try:
            db = self.manager.app.get_db()
            if register:
                self.manager.app.user_id = db.register(self.username.text.strip(), self.password.text)
            else:
                self.manager.app.user_id = db.login(self.username.text.strip(), self.password.text)
                if self.manager.app.user_id is None:
                    raise ValueError('Неверные учётные данные')
            self.manager.current = 'menu'
        except Exception as exc:
            self.status.text = f'Ошибка: {exc}'


class MenuScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical', padding=dp(30), spacing=dp(15))
        root.add_widget(Widget(size_hint_y=.3))
        root.add_widget(label('[b]DYNAMIC MAZE[/b]', 35, 75))
        root.add_widget(label('Генерация Прима · BFS · динамические стены', 15, 50))
        root.add_widget(button('НАЧАТЬ ИГРУ', lambda *_: self.start()))
        root.add_widget(button('РЕКОРДЫ', lambda *_: self.records(), (.13, .32, .44, 1)))
        root.add_widget(button('ВЫЙТИ ИЗ ПРОФИЛЯ', lambda *_: self.logout(), (.25, .26, .34, 1)))
        self.info = label('', 13, 110)
        root.add_widget(self.info)
        root.add_widget(Widget(size_hint_y=.3))
        self.add_widget(root)

    def start(self):
        self.manager.get_screen('game').new_game()
        self.manager.current = 'game'

    def records(self):
        try:
            rows = self.manager.app.get_db().leaderboard()
            self.info.text = '[b]ТОП ИГРОКОВ[/b]\n' + '\n'.join(f'{i}. {name}: {steps} шагов' for i, (name, steps) in enumerate(rows, 1)) if rows else 'Пока нет результатов'
        except Exception:
            self.info.text = 'Таблица рекордов доступна после настройки PostgreSQL'

    def logout(self):
        self.manager.app.user_id = None
        self.manager.current = 'auth'


class GameScreen(Screen):
    steps = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.maze = None
        self.player = (1, 1)
        self.wall_timer = None
        root = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(7))
        head = BoxLayout(size_hint_y=None, height=dp(50))
        head.add_widget(button('← МЕНЮ', lambda *_: self.exit_game(), (.25, .26, .34, 1)))
        self.stats = label('Шаги: 0', 17, 47)
        head.add_widget(self.stats)
        head.add_widget(button('НОВАЯ', lambda *_: self.new_game(), (.13, .32, .44, 1)))
        root.add_widget(head)
        self.board = GameWidget()
        root.add_widget(self.board)
        self.board.bind(size=self.board.redraw, pos=self.board.redraw)
        self.message = label('Двигайтесь стрелками клавиатуры или кнопками ниже', 13, 35)
        root.add_widget(self.message)
        for moves in (((0, -1),), ((-1, 0), (0, 1), (1, 0))):
            bar = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(47))
            for dx, dy in moves:
                direction = {(0,-1): '↑',(-1,0): '←',(0,1): '↓',(1,0): '→'}[(dx,dy)]
                bar.add_widget(button(direction, lambda *_, a=dx, b=dy: self.move(a,b), (.13, .30, .48, 1)))
            root.add_widget(bar)
        root.add_widget(button('ПОКАЗАТЬ / СКРЫТЬ МАРШРУТ', lambda *_: self.toggle_hint(), (.17, .37, .45, 1)))
        self.add_widget(root)
        Window.bind(on_key_down=self.key_down)

    def new_game(self):
        if self.wall_timer is not None:
            self.wall_timer.cancel()
        self.maze = Maze()
        self.player = self.maze.start
        self.steps = 0
        self.min_steps = len(self.maze.find_shortest_path()) - 1
        self.board.maze = self.maze
        self.board.player = self.player
        self.board.show_hint = False
        self.stats.text = f'Шаги: 0 · кратчайший: {self.min_steps}'
        self.message.text = 'Новые стены появляются каждые 8 секунд!'
        self.board.redraw()
        self.wall_timer = Clock.schedule_interval(self.new_wall, 8)

    def new_wall(self, dt):
        if self.manager.current != 'game':
            return
        if self.maze.add_random_wall(self.player):
            self.message.text = 'Появилась новая стена! Ищите обход.'
            self.board.redraw()

    def toggle_hint(self):
        self.board.show_hint = not self.board.show_hint
        self.board.redraw()

    def move(self, dx, dy):
        if self.manager.current != 'game' or self.maze is None:
            return
        next_pos = (self.player[0] + dx, self.player[1] + dy)
        if self.maze.walkable(*next_pos):
            self.player = next_pos
            self.steps += 1
            self.board.player = next_pos
            self.stats.text = f'Шаги: {self.steps} · кратчайший: {self.min_steps}'
            self.board.redraw()
            if next_pos == self.maze.end:
                if self.wall_timer:
                    self.wall_timer.cancel(); self.wall_timer = None
                self.manager.get_screen('victory').show_result(self.steps, self.min_steps, self.maze.added_walls)
                self.manager.current = 'victory'

    def key_down(self, window, key, scancode, codepoint, modifiers):
        if self.manager.current != 'game':
            return False
        mapping = {273:(0,-1),274:(0,1),276:(-1,0),275:(1,0),119:(0,-1),115:(0,1),97:(-1,0),100:(1,0)}
        if key in mapping:
            self.move(*mapping[key]); return True
        return False

    def exit_game(self):
        if self.wall_timer:
            self.wall_timer.cancel(); self.wall_timer = None
        self.manager.current = 'menu'


class VictoryScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical', spacing=dp(18), padding=dp(28))
        root.add_widget(Widget())
        root.add_widget(label('[b]ПОБЕДА![/b]', 34, 90))
        self.result_label = label('', 20, 130)
        root.add_widget(self.result_label)
        root.add_widget(button('СЫГРАТЬ ЕЩЁ', lambda *_: self.restart()))
        root.add_widget(button('В МЕНЮ', lambda *_: setattr(self.manager, 'current', 'menu'), (.25, .26, .34, 1)))
        root.add_widget(Widget())
        self.add_widget(root)

    def show_result(self, steps, minimum, walls):
        saved = 'Гостевой режим: результат не записан'
        if self.manager.app.user_id is not None:
            try:
                self.manager.app.get_db().save_result(self.manager.app.user_id, steps, minimum, walls)
                saved = 'Результат сохранён в PostgreSQL'
            except Exception as exc:
                saved = f'Не удалось сохранить результат: {exc}'
        self.result_label.text = f'Шагов: {steps}\nНачальный кратчайший путь: {minimum}\nНовых стен: {walls}\n\n{saved}'

    def restart(self):
        self.manager.get_screen('game').new_game()
        self.manager.current = 'game'


class MazeApp(App):
    def build(self):
        self.title = 'Dynamic Maze'
        self.user_id = None
        self._db = None
        screens = ScreenManager()
        screens.app = self
        for name, cls in [('auth', AuthScreen), ('menu', MenuScreen), ('game', GameScreen), ('victory', VictoryScreen)]:
            screens.add_widget(cls(name=name))
        return screens

    def get_db(self):
        if self._db is None:
            from db_config import DatabaseManager
            self._db = DatabaseManager()
        return self._db


if __name__ == '__main__':
    MazeApp().run()

#!/usr/bin/env python3
"""Stick Figure Fighter - Main Entry Point"""
import sys
import time
import argparse
import os
import math
from typing import Optional, List
from enum import Enum, auto
from dataclasses import dataclass

from game_engine import (
    GameState, GameLoop, Fighter, FighterStats,
    Stage, CONFIG, Vector2, FighterState, FOOT_OFFSET,
    create_game, run_headless_match, get_observation, get_action_from_index,
    InputState
)
from renderer import X11Renderer
from input_system import InputManager, print_controls, KeySym
from audio_system import (
    AudioManager, GameAudioCallbacks, SoundType,
    get_audio_manager, cleanup_audio
)
from training_mode import (
    TrainingModeManager, CPUBehavior, get_training_manager
)
from menu_system import MenuSystem, MenuRenderer, MenuState, MatchSettings, GameModeSelection
from characters import CharacterType
from replay_system import (
    ReplayRecorder, ReplayPlayer, ReplayBrowser,
    get_replay_recorder, get_replay_player, get_replay_browser
)
from gamepad_input import get_gamepad_manager

class GameMode(Enum):
    """Current game mode."""
    MENU = auto()
    COUNTDOWN = auto()
    MATCH = auto()
    RESULTS = auto()
    PAUSED = auto()
    REPLAY_BROWSER = auto()
    REPLAY_PLAYBACK = auto()

@dataclass
class CountdownState:
    """Countdown state before match starts."""
    countdown_frame: int = 0
    countdown_value: int = 3
    sound_played: bool = False
    total_frames: int = 180

    entrance_complete: bool = False
    entrance_frames: int = 60
    original_positions: Optional[List[Vector2]] = None

@dataclass
class MatchResults:
    """Post-match results data."""
    winner: Optional[int]
    p1_character: str
    p2_character: str
    p1_stocks: int
    p2_stocks: int
    p1_damage: float
    p2_damage: float
    p1_max_combo: int
    p2_max_combo: int
    total_frames: int
    stage_name: str

    @property
    def match_time_str(self) -> str:
        """Get formatted match time."""
        seconds = self.total_frames / 60
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}:{secs:02d}"

class StickFighterGame:
    """Main game class that integrates all systems."""

    def __init__(self, display_name: Optional[str] = None, headless: bool = False,
                 skip_menus: bool = False,
                 stage_name: str = "battlefield",
                 p1_character: Optional[str] = None,
                 p2_character: Optional[str] = None,
                 training_mode: bool = False,
                 use_sprites: Optional[bool] = None, pose_source: Optional[str] = None):
        """Initialize the game."""
        self.display_name = display_name
        self.headless = headless
        self.skip_menus = skip_menus
        self.training_mode = training_mode

        self.default_stage = stage_name
        self.default_p1 = p1_character
        self.default_p2 = p2_character

        self.renderer: Optional[X11Renderer] = None
        if not headless:
            self.renderer = X11Renderer(
                display_name=display_name,
                title="Stick Figure Fighter",
                use_sprites=use_sprites,
                pose_source=pose_source,
            )

        self.input_manager = InputManager(display_name)

        self.mode = GameMode.MENU if not skip_menus else GameMode.MATCH

        self.menu_system = MenuSystem()
        self.menu_renderer: Optional[MenuRenderer] = None
        if self.renderer:
            self.menu_renderer = MenuRenderer(self.renderer)
            self.menu_renderer.set_menu(self.menu_system)

        self.game_state: Optional[GameState] = None
        self.game_loop: Optional[GameLoop] = None

        self.match_results: Optional[MatchResults] = None
        self.results_timer: int = 0
        self.results_selection: int = 0

        self.countdown_state: Optional[CountdownState] = None
        self.saved_settings: Optional[MatchSettings] = None

        self.pause_menu_selection: int = 0
        self._prev_pause_up: bool = False
        self._prev_pause_down: bool = False
        self._prev_pause_select: bool = False

        self.show_hitboxes = False
        self.show_hurtboxes = False
        self._prev_debug_key = False
        self._prev_pause_key = False
        self._prev_escape_key = False

        self._prev_f1_key = False
        self._prev_f2_key = False
        self._prev_f3_key = False
        self._prev_f4_key = False
        self._prev_f5_key = False
        self._prev_f6_key = False
        self._prev_r_key = False
        self._prev_t_key = False

        self._prev_f10_key = False
        self._prev_f9_key = False

        self.quit_requested = False
        self.frame_count = 0

        self.frame_times: List[float] = []
        self.last_frame_time: float = time.perf_counter()
        self.show_fps: bool = False
        self._present_at = None

        self.audio: Optional[AudioManager] = None
        self.audio_callbacks: Optional[GameAudioCallbacks] = None
        if not headless:
            self.audio = get_audio_manager()
            self.audio_callbacks = GameAudioCallbacks(self.audio)

            self.menu_system.on_cursor_move = lambda: self.audio.play(SoundType.MENU_MOVE, 0.5)
            self.menu_system.on_select = lambda: self.audio.play(SoundType.MENU_SELECT, 0.7)
            self.menu_system.on_back = lambda: self.audio.play(SoundType.MENU_BACK, 0.5)

            self.menu_system.on_char_cursor_move = lambda char_name: self._play_char_preview(char_name)
            self.menu_system.on_char_locked = lambda char_name: self._play_char_lock(char_name)

        self.training_manager: Optional[TrainingModeManager] = None
        if not headless:
            self.training_manager = get_training_manager()

        self.replay_recorder: Optional[ReplayRecorder] = None
        self.replay_player: Optional[ReplayPlayer] = None
        self.replay_browser: Optional[ReplayBrowser] = None
        self.replay_frame: int = 0
        self.replay_paused: bool = False

        if not headless:
            self.replay_recorder = get_replay_recorder()
            self.replay_player = get_replay_player()
            self.replay_browser = get_replay_browser()

        if self.audio and not headless:
            self.menu_system.on_settings_changed = self._on_settings_changed

        # Visual themes
        self.menu_system.on_theme_changed = self._on_theme_changed
        if self.renderer:
            import themes
            self.menu_system.available_themes = themes.available() if self.renderer.gfx else ['classic']

        if skip_menus:
            self._start_match_from_args()

    def _on_settings_changed(self):
        """Called when settings are changed in the settings menu."""
        if self.audio and self.menu_system._settings_manager:
            settings = self.menu_system._settings_manager.settings

            self.audio.set_volume(settings.audio.master_volume)

            self.audio.set_enabled(not settings.audio.muted)

            if not settings.audio.muted:
                self.audio.play(SoundType.MENU_MOVE, 0.5)

    def _start_match_from_args(self):
        """Start a match using command-line arguments."""
        settings = MatchSettings()
        settings.stage_name = self.default_stage
        settings.p1_character = self.default_p1 or "FLEX"
        settings.p2_character = self.default_p2 or "FLEX"
        settings.is_training_mode = self.training_mode
        self._start_match(settings)

    def _start_match(self, settings: MatchSettings):
        """Start a match with the given settings."""

        time_limit_frames = 0
        if settings.time_limit > 0:
            time_limit_frames = settings.time_limit * 60 * 60

        self.game_state = create_game(
            settings.stage_name,
            settings.p1_character,
            settings.p2_character,
            stock_count=settings.stock_count,
            time_limit=time_limit_frames
        )

        self.game_loop = GameLoop(self.game_state, headless=self.headless)

        self.game_loop.on_frame_update = self._on_frame_update
        if not self.headless:
            self.game_loop.on_render = self._on_render
        self.game_loop.on_match_end = self._on_match_end

        if not self.headless and self.renderer:
            self.renderer.prepare_stage(self.game_state.stage)
            if self.renderer.themed:
                self.renderer.theme.reset_match()
            self.game_loop.on_hit = self._on_hit
            self.game_loop.on_projectile_hit = self._on_projectile_hit
            self.game_loop.on_reflect = self._on_reflect
            self.game_loop.on_land = self._on_land

            self.game_loop.on_dodge = self._on_dodge

        if settings.is_training_mode and self.training_manager:
            self.training_manager.cpu_controller.enable(CPUBehavior.RANDOM)
            print("[TRAINING] CPU enabled (P2 is CPU controlled)")
            print("[TRAINING] F1: Toggle CPU | F2: Cycle behavior | F3: Frame data | F4: Difficulty")
            print("[TRAINING] F7: Input History | F8: Move List | Tab: Hitbox Mode")

            from characters import get_character_attacks, CharacterType
            try:
                p1_char_type = CharacterType[settings.p1_character or "FLEX"]
                p1_attacks = get_character_attacks(p1_char_type)
                self.training_manager.move_list.set_character(p1_char_type, p1_attacks)
            except (KeyError, ValueError):
                pass

        self.saved_settings = settings
        self.countdown_state = CountdownState()

        if self.replay_recorder and self.mode != GameMode.REPLAY_PLAYBACK:
            self.replay_recorder.start_recording(
                p1_character=settings.p1_character or "FLEX",
                p2_character=settings.p2_character or "FLEX",
                stage_name=settings.stage_name,
                stock_count=settings.stock_count,
                time_limit=time_limit_frames
            )

        self.mode = GameMode.COUNTDOWN

        mode_str = "TRAINING" if settings.is_training_mode else "VERSUS"
        print(f"\n=== {mode_str} MATCH START ===")
        print(f"P1: {settings.p1_character} vs P2: {settings.p2_character}")
        print(f"Stage: {settings.stage_name}")
        print(f"Stocks: {settings.stock_count}")
        if settings.time_limit > 0:
            print(f"Time: {settings.time_limit} min")

    def _end_match(self):
        """End the current match and show results."""
        if not self.game_state:
            return

        settings = self.menu_system.settings

        self.match_results = MatchResults(
            winner=self.game_state.winner,
            p1_character=settings.p1_character or "FLEX",
            p2_character=settings.p2_character or "FLEX",
            p1_stocks=self.game_state.fighters[0].stocks,
            p2_stocks=self.game_state.fighters[1].stocks,
            p1_damage=self.game_state.fighters[0].damage_percent,
            p2_damage=self.game_state.fighters[1].damage_percent,
            p1_max_combo=self.game_state.max_combos[0],
            p2_max_combo=self.game_state.max_combos[1],
            total_frames=self.game_state.frame,
            stage_name=settings.stage_name
        )

        if self.replay_recorder and self.replay_recorder.is_recording:
            self.replay_recorder.finish_recording(
                winner=self.game_state.winner,
                p1_stocks=self.game_state.fighters[0].stocks,
                p2_stocks=self.game_state.fighters[1].stocks,
                p1_max_combo=self.game_state.max_combos[0],
                p2_max_combo=self.game_state.max_combos[1]
            )
            try:
                self.replay_recorder.save()
            except Exception as e:
                print(f"[REPLAY] Failed to save: {e}")

        self.results_timer = 0
        self.results_selection = 0
        self.mode = GameMode.RESULTS

        if self.audio:
            self.audio.stop_ambient()

        if self.audio:
            self.audio.play(SoundType.MATCH_END, 0.8)

    def _handle_menu_input(self):
        """Handle input while in menu mode."""
        self.input_manager.poll()

        if self.input_manager.quit_requested:
            self.quit_requested = True
            return

        p1_inputs = {
            'left': self.input_manager.keyboard.is_key_pressed(0x0061),
            'right': self.input_manager.keyboard.is_key_pressed(0x0064),
            'up': self.input_manager.keyboard.is_key_pressed(0x0077),
            'down': self.input_manager.keyboard.is_key_pressed(0x0073),
            'attack': self.input_manager.keyboard.is_key_pressed(0x006a),
            'jump': self.input_manager.keyboard.is_key_pressed(0x0020),
            'special': self.input_manager.keyboard.is_key_pressed(0x006b),
        }

        p2_inputs = {
            'left': self.input_manager.keyboard.is_key_pressed(0xff51),
            'right': self.input_manager.keyboard.is_key_pressed(0xff53),
            'up': self.input_manager.keyboard.is_key_pressed(0xff52),
            'down': self.input_manager.keyboard.is_key_pressed(0xff54),
            'attack': self.input_manager.keyboard.is_key_pressed(0xffb1),
            'jump': self.input_manager.keyboard.is_key_pressed(0xff0d),
            'special': self.input_manager.keyboard.is_key_pressed(0xffb2),
        }

        continue_menu = self.menu_system.update(p1_inputs, p2_inputs, self.frame_count)

        if self.menu_system.quit_requested:
            self.quit_requested = True
            return

        if not continue_menu:
            if self.menu_system.is_ready_to_start():
                if self.audio:
                    self.audio.play(SoundType.MENU_SELECT, 0.7)

                self._start_match(self.menu_system.settings)
            elif self.menu_system.game_mode == GameModeSelection.REPLAYS:
                if self.replay_browser:
                    self.replay_browser.refresh()
                    self.mode = GameMode.REPLAY_BROWSER
                    if self.audio:
                        self.audio.play(SoundType.MENU_SELECT, 0.7)
                else:
                    self.menu_system.state = MenuState.TITLE
                    return

        if self.menu_renderer:
            self.menu_renderer.render(self.frame_count)

    def _handle_countdown(self):
        """Handle the pre-match countdown."""
        if not self.countdown_state:
            self.mode = GameMode.MATCH
            return

        self.input_manager.poll()

        if self.input_manager.quit_requested:
            self.quit_requested = True
            return

        cs = self.countdown_state
        cs.countdown_frame += 1

        if not cs.entrance_complete and self.game_state:
            if cs.original_positions is None:
                cs.original_positions = []
                for fighter in self.game_state.fighters:
                    cs.original_positions.append(Vector2(fighter.position.x, fighter.position.y))

                    fighter.position.y = -100
                    fighter.state = FighterState.ENTERING

            entrance_progress = min(1.0, cs.countdown_frame / cs.entrance_frames)

            eased_progress = 1.0 - pow(1.0 - entrance_progress, 3)

            for i, fighter in enumerate(self.game_state.fighters):
                if i < len(cs.original_positions):
                    target_y = cs.original_positions[i].y
                    start_y = -100
                    fighter.position.y = start_y + (target_y - start_y) * eased_progress

                    if entrance_progress >= 1.0:
                        fighter.state = FighterState.IDLE

            if entrance_progress >= 1.0:
                cs.entrance_complete = True

        countdown_start_frame = cs.entrance_frames
        countdown_frame = max(0, cs.countdown_frame - countdown_start_frame)

        frames_per_count = 60

        if countdown_frame < frames_per_count:
            new_value = 3
        elif countdown_frame < frames_per_count * 2:
            new_value = 2
        elif countdown_frame < frames_per_count * 3:
            new_value = 1
        else:
            new_value = 0

        if cs.entrance_complete:
            if new_value != cs.countdown_value or not cs.sound_played:
                cs.countdown_value = new_value
                cs.sound_played = True

                if self.audio:
                    if new_value == 3:
                        self.audio.play(SoundType.COUNTDOWN_3, 0.8)
                    elif new_value == 2:
                        self.audio.play(SoundType.COUNTDOWN_2, 0.8)
                    elif new_value == 1:
                        self.audio.play(SoundType.COUNTDOWN_1, 0.8)
                    elif new_value == 0:
                        self.audio.play(SoundType.COUNTDOWN_GO, 1.0)

        total_entrance_and_countdown = cs.entrance_frames + cs.total_frames + 30
        if cs.countdown_frame >= total_entrance_and_countdown:
            self.mode = GameMode.MATCH
            self.countdown_state = None

            if self.audio and self.game_state:
                self.audio.start_ambient(self.game_state.stage.name)

            self._on_render(self.game_state)
            return

        self._render_countdown()

    def _render_countdown(self):
        """Render the countdown overlay."""
        if not self.renderer or not self.game_state or not self.countdown_state:
            return

        cs = self.countdown_state

        self._on_render(self.game_state, present=False)
        if self.renderer.themed:
            import screens
            screens.countdown(self.renderer.theme, cs)
            self.renderer.flip()
            return

        # Prior art — SFF countdown pulse and Full_Assets/styles.css (2026), Porter & Duff (1984).
        # PS1 adapts the timing to centered, alpha-composited type. Unverified — lead to check "source over".
        c = self.renderer.canvas
        mid = self.renderer.width / 2
        y = self.renderer.height / 2
        frame = cs.countdown_frame - cs.entrance_frames
        pulse = (1 - frame % 60 / 60)**3
        if not cs.entrance_complete:
            label = "READY"
            size = 48 + 2 * math.sin(cs.countdown_frame * .2)
        elif cs.countdown_value:
            label = str(cs.countdown_value)
            size = 84 + 24 * pulse
        else:
            label = "GO!"
            size = 76 + 24 * pulse

        accent = (255, 205, 107) if cs.countdown_value else (108, 255, 178)
        c.save()
        c.color((9, 7, 15), .30 if cs.entrance_complete else .16)
        c.rect(0, 0, self.renderer.width, self.renderer.height)
        margin = size * len(label) * .44
        c.width(3)
        for direction, fighter in zip((-1, 1), self.game_state.fighters):
            c.color(self.renderer._ink(fighter))
            x = mid + margin * direction
            c.line(x, y, x + direction*64, y)
        c.color((10, 5, 12), .7)
        c.text(mid, y + size*.36 + 5, label, size, True, .5)
        c.color(accent, .8)
        c.text(mid, y + size*.36 + 2, label, size, True, .5)
        c.color((255, 249, 225) if cs.countdown_value else accent)
        c.text(mid, y + size*.36, label, size, True, .5)
        c.restore()
        self.renderer.flip()

    def _handle_results_input(self):
        """Handle input on results screen."""
        self.input_manager.poll()

        if self.input_manager.quit_requested:
            self.quit_requested = True
            return

        self.results_timer += 1

        if self.results_timer < 60:
            self._render_results()
            return

        left = self.input_manager.keyboard.is_key_pressed(0x0061) or self.input_manager.keyboard.is_key_pressed(0xff51)
        right = self.input_manager.keyboard.is_key_pressed(0x0064) or self.input_manager.keyboard.is_key_pressed(0xff53)

        prev_selection = self.results_selection
        if left and not self._prev_left_key:
            self.results_selection = 0
        elif right and not self._prev_right_key:
            self.results_selection = 1
        self._prev_left_key = left
        self._prev_right_key = right

        if prev_selection != self.results_selection and self.audio:
            self.audio.play(SoundType.MENU_MOVE, 0.5)

        confirm = (self.input_manager.keyboard.is_key_pressed(0x006a) or
                   self.input_manager.keyboard.is_key_pressed(0x0020) or
                   self.input_manager.keyboard.is_key_pressed(0xffb1) or
                   self.input_manager.keyboard.is_key_pressed(0xff0d))

        if confirm and not self._prev_confirm_key:
            if self.audio:
                self.audio.play(SoundType.MENU_SELECT, 0.7)

            if self.results_selection == 0:
                self._start_match(self.menu_system.settings)
            else:
                self.menu_system.reset()
                self.mode = GameMode.MENU
        self._prev_confirm_key = confirm

        self._render_results()

    def _render_results(self):
        """Render the results screen with victory animations (Cycle 9)."""
        if not self.renderer or not self.match_results:
            return

        if self.renderer.themed:
            import screens
            screens.results(self.renderer.theme, self.match_results, self.results_timer,
                            self.results_selection, self.frame_count)
            self.renderer.flip()
            return

        r = self.match_results
        center_x = self.renderer.width // 2
        frame = self.results_timer

        self.renderer.set_color_rgb(20, 25, 35)
        self.renderer.draw_rect(0, 0, self.renderer.width, self.renderer.height, filled=True)

        if r.winner is not None:
            spotlight_x = center_x - 200 if r.winner == 0 else center_x + 200

            for radius in range(150, 0, -15):
                brightness = 25 + int((150 - radius) / 150 * 30)
                self.renderer.set_color_rgb(brightness + 5, brightness + 5, brightness + 10)
                self.renderer.draw_circle(spotlight_x, 280, radius, filled=True)

        self._render_confetti(frame)

        if r.winner is not None:
            winner_name = r.p1_character if r.winner == 0 else r.p2_character
            title = f"PLAYER {r.winner + 1} WINS!"
            color = (255, 100, 100) if r.winner == 0 else (100, 100, 255)
        else:
            title = "DRAW!"
            color = (255, 255, 100)

        title_scale = 1.0 + math.sin(frame * 0.1) * 0.05
        self.renderer.set_color_rgb(*color)
        self.renderer.draw_text(center_x - len(title) * 5, 60, title)

        self._render_results_characters(r, frame)

        stats_y = 380
        self.renderer.set_color('white')

        self.renderer.draw_text(center_x - 200, stats_y, f"Stocks: {r.p1_stocks}")
        self.renderer.draw_text(center_x + 100, stats_y, f"Stocks: {r.p2_stocks}")

        self.renderer.draw_text(center_x - 200, stats_y + 25, f"Damage: {r.p1_damage:.1f}%")
        self.renderer.draw_text(center_x + 100, stats_y + 25, f"Damage: {r.p2_damage:.1f}%")

        self.renderer.draw_text(center_x - 200, stats_y + 50, f"Max Combo: {r.p1_max_combo}")
        self.renderer.draw_text(center_x + 100, stats_y + 50, f"Max Combo: {r.p2_max_combo}")

        self.renderer.set_color_rgb(150, 150, 150)
        self.renderer.draw_text(center_x - 60, stats_y + 90, f"Match Time: {r.match_time_str}")
        self.renderer.draw_text(center_x - 60, stats_y + 115, f"Stage: {r.stage_name.replace('_', ' ').title()}")

        if self.results_timer >= 60:
            options_y = 450

            if self.results_selection == 0:
                self.renderer.set_color_rgb(100, 255, 100)
                self.renderer.draw_rect(center_x - 180, options_y - 5, 120, 35, filled=True)
                self.renderer.set_color_rgb(20, 40, 20)
            else:
                self.renderer.set_color_rgb(80, 80, 80)
                self.renderer.draw_rect(center_x - 180, options_y - 5, 120, 35, filled=False)
                self.renderer.set_color('white')
            self.renderer.draw_text(center_x - 165, options_y + 5, "REMATCH")

            if self.results_selection == 1:
                self.renderer.set_color_rgb(100, 255, 100)
                self.renderer.draw_rect(center_x + 60, options_y - 5, 160, 35, filled=True)
                self.renderer.set_color_rgb(20, 40, 20)
            else:
                self.renderer.set_color_rgb(80, 80, 80)
                self.renderer.draw_rect(center_x + 60, options_y - 5, 160, 35, filled=False)
                self.renderer.set_color('white')
            self.renderer.draw_text(center_x + 70, options_y + 5, "CHARACTER SELECT")

            self.renderer.set_color_rgb(100, 100, 100)
            self.renderer.draw_text(center_x - 120, 520, "Left/Right: Select | Attack/Jump: Confirm")
        else:
            dots = "." * ((self.results_timer // 15) % 4)
            self.renderer.set_color_rgb(100, 100, 100)
            self.renderer.draw_text(center_x - 40, 450, f"Loading{dots}")

        self.renderer.flip()

    def _render_confetti(self, frame: int):
        """Render falling confetti particles (Cycle 9)."""
        if not self.renderer:
            return

        colors = [
            (255, 100, 100),
            (100, 255, 100),
            (100, 100, 255),
            (255, 255, 100),
            (255, 100, 255),
            (100, 255, 255),
        ]

        for i in range(30):
            seed = i * 127 + 37
            x_base = (seed * 17) % self.renderer.width
            fall_speed = 2 + (seed % 4)
            sway_amp = 20 + (seed % 30)
            sway_freq = 0.05 + (seed % 10) * 0.01

            y = (frame * fall_speed + seed * 7) % (self.renderer.height + 100) - 50

            x = x_base + int(math.sin(frame * sway_freq + seed) * sway_amp)

            rotation = (frame * 3 + seed) % 360
            w = 4 + int(abs(math.sin(math.radians(rotation))) * 6)
            h = 4 + int(abs(math.cos(math.radians(rotation))) * 6)

            color = colors[i % len(colors)]
            self.renderer.set_color_rgb(*color)
            self.renderer.draw_rect(x, y, w, h, filled=True)

    def _render_results_characters(self, r: 'MatchResults', frame: int):
        """Render winner with victory pose, loser with defeat pose (Cycle 9)."""
        if not self.renderer:
            return

        center_x = self.renderer.width // 2
        from characters import get_character_color

        p1_color = get_character_color(CharacterType[r.p1_character])
        p2_color = get_character_color(CharacterType[r.p2_character])

        p1_x = center_x - 200
        p2_x = center_x + 200
        char_y = 280

        p1_is_winner = r.winner == 0
        self._render_results_stick_figure(p1_x, char_y, p1_color, frame, p1_is_winner)

        p2_is_winner = r.winner == 1
        self._render_results_stick_figure(p2_x, char_y, p2_color, frame, p2_is_winner)

        self.renderer.set_color_rgb(*p1_color)
        self.renderer.draw_text(p1_x - 25, char_y + 90, f"P1: {r.p1_character}")

        self.renderer.set_color_rgb(*p2_color)
        self.renderer.draw_text(p2_x - 25, char_y + 90, f"P2: {r.p2_character}")

    def _render_results_stick_figure(self, cx: int, cy: int, color: tuple,
                                      frame: int, is_winner: bool):
        """Render a stick figure with victory or defeat pose."""
        self.renderer.set_color_rgb(*color)

        scale = 1.8
        head_radius = int(15 * scale)

        if is_winner:
            jump_cycle = abs(math.sin(frame * 0.15))
            jump_height = int(jump_cycle * 15)

            pump_phase = (frame // 20) % 3

            head_y = cy - 50 - jump_height
            neck_y = head_y + head_radius
            hip_y = neck_y + int(40 * scale)
            shoulder_y = neck_y + int(10 * scale)

            self.renderer.draw_circle(cx, head_y, head_radius, filled=True)

            self.renderer.draw_line(cx, neck_y, cx, hip_y)

            arm_wave = int(math.sin(frame * 0.2) * 5)
            if pump_phase == 0:
                self.renderer.draw_line(cx, shoulder_y, cx - 30 - arm_wave, shoulder_y - 40)
                self.renderer.draw_line(cx, shoulder_y, cx + 30 + arm_wave, shoulder_y - 40)
            elif pump_phase == 1:
                self.renderer.draw_line(cx, shoulder_y, cx - 25, shoulder_y - 50 - int(math.sin(frame * 0.3) * 5))
                self.renderer.draw_line(cx, shoulder_y, cx + 30, shoulder_y + 10)
            else:
                self.renderer.draw_line(cx, shoulder_y, cx - 30, shoulder_y + 10)
                self.renderer.draw_line(cx, shoulder_y, cx + 25, shoulder_y - 50 - int(math.sin(frame * 0.3) * 5))

            self.renderer.draw_line(cx, hip_y, cx - 10, hip_y + 50 + jump_height // 2)
            self.renderer.draw_line(cx, hip_y, cx + 10, hip_y + 50 + jump_height // 2)

            if jump_cycle < 0.1 and frame % 60 < 15:
                dust_frame = frame % 60
                dust_alpha = 1.0 - (dust_frame / 15)
                dust_spread = dust_frame * 3
                gray = int(150 * dust_alpha)
                self.renderer.set_color_rgb(gray, gray, gray)

                self.renderer.draw_circle(cx - 15 - dust_spread, hip_y + 55, int(4 + dust_frame * 0.5), filled=True)

                self.renderer.draw_circle(cx + 15 + dust_spread, hip_y + 55, int(4 + dust_frame * 0.5), filled=True)
                self.renderer.set_color_rgb(*color)

            for i in range(6):
                sparkle_angle = (frame * 5 + i * 60) % 360
                sparkle_dist = 55 + int(math.sin(frame * 0.12 + i) * 12)
                sx = cx + int(math.cos(math.radians(sparkle_angle)) * sparkle_dist)
                sy = cy - 30 + int(math.sin(math.radians(sparkle_angle)) * sparkle_dist * 0.6)

                if i % 3 == 0:
                    self.renderer.set_color_rgb(255, 255, 200)
                elif i % 3 == 1:
                    self.renderer.set_color_rgb(255, 200, 150)
                else:
                    self.renderer.set_color_rgb(200, 220, 255)

                self.renderer.draw_line(sx - 5, sy, sx + 5, sy)
                self.renderer.draw_line(sx, sy - 5, sx, sy + 5)

                self.renderer.draw_line(sx - 3, sy - 3, sx + 3, sy + 3)
                self.renderer.draw_line(sx - 3, sy + 3, sx + 3, sy - 3)

            self.renderer.set_color_rgb(*color)

            glow_pulse = int(math.sin(frame * 0.1) * 5)
            self.renderer.set_color_rgb(255, 220, 100)
            self.renderer.draw_circle(cx, cy - 20, 65 + glow_pulse, filled=False)
            self.renderer.set_color_rgb(*color)

        else:
            sway_x = int(math.sin(frame * 0.03) * 4)
            slump = int(math.sin(frame * 0.05) * 2)

            sigh_cycle = (frame % 180)
            sigh_extra = 0
            if sigh_cycle < 20:
                sigh_extra = int(math.sin(sigh_cycle * math.pi / 20) * 5)

            head_y = cy - 30 + slump + sigh_extra
            neck_y = head_y + head_radius
            hip_y = neck_y + int(35 * scale)
            shoulder_y = neck_y + int(10 * scale)

            self.renderer.draw_circle(cx + 5 + sway_x, head_y + 10, head_radius, filled=True)

            self.renderer.draw_line(cx + sway_x // 2, neck_y, cx + 10 + sway_x, hip_y)

            self.renderer.draw_line(cx + 5 + sway_x, shoulder_y, cx - 15 + sway_x, hip_y + 10 + slump)
            self.renderer.draw_line(cx + 5 + sway_x, shoulder_y, cx + 25 + sway_x, hip_y + 5 + slump)

            self.renderer.draw_line(cx + 10, hip_y, cx + sway_x // 2, hip_y + 55)
            self.renderer.draw_line(cx + 10, hip_y, cx + 20 + sway_x // 2, hip_y + 55)

            self.renderer.set_color_rgb(40, 40, 50)
            shadow_width = 40 + int(abs(sway_x))
            self.renderer.draw_rect(cx - shadow_width // 2, hip_y + 52, shadow_width, 8, filled=True)
            self.renderer.set_color_rgb(*color)

    def _handle_replay_browser(self):
        """Handle input and rendering for the replay browser."""
        if not self.replay_browser or not self.renderer:
            self.mode = GameMode.MENU
            return

        self.input_manager.poll()

        if self.input_manager.quit_requested:
            self.quit_requested = True
            return

        up = self.input_manager.keyboard.is_key_pressed(0x0077) or self.input_manager.keyboard.is_key_pressed(0xff52)
        down = self.input_manager.keyboard.is_key_pressed(0x0073) or self.input_manager.keyboard.is_key_pressed(0xff54)

        if up and not getattr(self, '_prev_replay_up', False):
            self.replay_browser.move_cursor(-1)
            if self.audio:
                self.audio.play(SoundType.MENU_MOVE, 0.5)
        self._prev_replay_up = up

        if down and not getattr(self, '_prev_replay_down', False):
            self.replay_browser.move_cursor(1)
            if self.audio:
                self.audio.play(SoundType.MENU_MOVE, 0.5)
        self._prev_replay_down = down

        back = (self.input_manager.keyboard.is_key_pressed(0x006b) or
                self.input_manager.keyboard.is_key_pressed(0xffb2) or
                self.input_manager.keyboard.is_key_pressed(0xff1b))
        if back and not getattr(self, '_prev_replay_back', False):
            self.menu_system.state = MenuState.TITLE
            self.mode = GameMode.MENU
            if self.audio:
                self.audio.play(SoundType.MENU_BACK, 0.5)
            return
        self._prev_replay_back = back

        confirm = (self.input_manager.keyboard.is_key_pressed(0x006a) or
                   self.input_manager.keyboard.is_key_pressed(0x0020) or
                   self.input_manager.keyboard.is_key_pressed(0xffb1) or
                   self.input_manager.keyboard.is_key_pressed(0xff0d))
        if confirm and not getattr(self, '_prev_replay_confirm', False):
            entry = self.replay_browser.get_selected()
            if entry and self.replay_player:
                if self.replay_player.load(entry.filename):
                    self._start_replay_playback()
                    if self.audio:
                        self.audio.play(SoundType.MENU_SELECT, 0.7)
                    return
        self._prev_replay_confirm = confirm

        delete = self.input_manager.keyboard.is_key_pressed(0x0078)
        if delete and not getattr(self, '_prev_replay_delete', False):
            if self.replay_browser.delete_selected():
                if self.audio:
                    self.audio.play(SoundType.MENU_BACK, 0.5)
        self._prev_replay_delete = delete

        self._render_replay_browser()

    def _render_replay_browser(self):
        """Render the replay browser screen."""
        if not self.renderer or not self.replay_browser:
            return

        if self.renderer.themed:
            import screens
            screens.replay_browser(self.renderer.theme, self.replay_browser, self.frame_count)
            self.renderer.flip()
            return

        self.renderer.set_color_rgb(20, 25, 35)
        self.renderer.draw_rect(0, 0, self.renderer.width, self.renderer.height, filled=True)

        center_x = self.renderer.width // 2

        self.renderer.set_color_rgb(255, 200, 100)
        self.renderer.draw_text(center_x - 50, 40, "REPLAYS")

        if self.replay_browser.is_empty:
            self.renderer.set_color_rgb(150, 150, 160)
            self.renderer.draw_text(center_x - 80, 200, "No replays saved yet")
            self.renderer.draw_text(center_x - 100, 240, "Play some matches first!")
        else:
            y = 100
            visible = self.replay_browser.get_visible_entries()

            for idx, entry in visible:
                is_selected = idx == self.replay_browser.cursor

                if is_selected:
                    self.renderer.set_color_rgb(50, 50, 60)
                    self.renderer.draw_rect(100, y - 5, self.renderer.width - 200, 50, filled=True)

                    self.renderer.set_color_rgb(255, 200, 100)
                    self.renderer.draw_rect(100, y - 5, self.renderer.width - 200, 50, filled=False)

                    pulse = int(math.sin(self.frame_count * 0.2) * 3)
                    self.renderer.draw_line(80 + pulse, y + 15, 90 + pulse, y + 10)
                    self.renderer.draw_line(80 + pulse, y + 15, 90 + pulse, y + 20)

                self.renderer.set_color('white' if is_selected else 'gray')
                self.renderer.draw_text(120, y + 5, entry.display_name)

                self.renderer.set_color_rgb(150, 150, 160)
                self.renderer.draw_text(120, y + 25, entry.display_info)

                y += 55

        self.renderer.set_color_rgb(80, 80, 90)
        self.renderer.draw_text(center_x - 150, self.renderer.height - 50,
                               "Up/Down: Select | Attack: Play | Special: Back")
        self.renderer.draw_text(center_x - 80, self.renderer.height - 30,
                               "X: Delete Replay")

        self.renderer.flip()

    def _start_replay_playback(self):
        """Start playing back a loaded replay."""
        if not self.replay_player or not self.replay_player.metadata:
            return

        settings = MatchSettings()
        replay_settings = self.replay_player.get_match_settings()
        settings.p1_character = replay_settings['p1_character']
        settings.p2_character = replay_settings['p2_character']
        settings.stage_name = replay_settings['stage_name']
        settings.stock_count = replay_settings['stock_count']
        settings.time_limit = replay_settings.get('time_limit', 0) // 3600
        settings.is_training_mode = False

        self.menu_system.settings = settings

        time_limit_frames = replay_settings.get('time_limit', 0)

        from game_engine import create_game
        self.game_state = create_game(
            settings.stage_name,
            settings.p1_character,
            settings.p2_character,
            stock_count=settings.stock_count,
            time_limit=time_limit_frames
        )

        self.game_loop = GameLoop(self.game_state, headless=self.headless)
        self.game_loop.on_frame_update = self._on_replay_frame_update
        if not self.headless:
            self.game_loop.on_render = self._on_render
        self.game_loop.on_match_end = self._on_replay_end

        if not self.headless and self.renderer:
            self.renderer.prepare_stage(self.game_state.stage)
            if self.renderer.themed:
                self.renderer.theme.reset_match()
            self.game_loop.on_hit = self._on_hit
            self.game_loop.on_projectile_hit = self._on_projectile_hit
            self.game_loop.on_reflect = self._on_reflect
            self.game_loop.on_land = self._on_land
            self.game_loop.on_dodge = self._on_dodge

        self.replay_player.reset()
        self.replay_frame = 0
        self.replay_paused = False

        self.mode = GameMode.REPLAY_PLAYBACK

        print(f"\n=== REPLAY PLAYBACK ===")
        print(f"{settings.p1_character} vs {settings.p2_character}")
        print(f"Stage: {settings.stage_name}")
        print(f"Total frames: {self.replay_player.total_frames}")

    def _on_replay_frame_update(self, state: GameState):
        """Called every frame during replay playback - applies recorded inputs."""
        self.input_manager.poll()

        if self.input_manager.quit_requested:
            self.quit_requested = True
            if self.game_loop:
                self.game_loop.stop()
            return

        pause_key = self.input_manager.pause_requested
        if pause_key and not self._prev_pause_key:
            self.replay_paused = not self.replay_paused
        self._prev_pause_key = pause_key

        escape_key = self.input_manager.keyboard.is_key_pressed(0xff1b)
        if escape_key and not self._prev_escape_key:
            self.mode = GameMode.REPLAY_BROWSER
            if self.game_loop:
                self.game_loop.stop()
            return
        self._prev_escape_key = escape_key

        if not self.replay_paused and self.replay_player:
            if self.replay_frame < self.replay_player.total_frames:
                p1_input, p2_input = self.replay_player.get_frame_inputs(self.replay_frame)
                state.fighters[0].input = p1_input
                state.fighters[1].input = p2_input
                self.replay_frame += 1
            else:
                if self.game_loop:
                    self.game_loop.stop()

    def _on_replay_end(self, state: GameState):
        """Called when replay playback ends."""
        print("\n=== REPLAY FINISHED ===")

        self.mode = GameMode.REPLAY_BROWSER
        if self.replay_browser:
            self.replay_browser.refresh()

    def _handle_replay_playback(self):
        """Handle replay playback mode."""
        if self.game_loop and self.game_state:
            if not self.game_loop.step():
                if self.mode == GameMode.REPLAY_PLAYBACK:
                    self._on_replay_end(self.game_state)
            else:
                if self.game_loop.on_render and self.game_state:
                    self.game_loop.on_render(self.game_state)

                    self._draw_replay_overlay()
        else:
            self.mode = GameMode.REPLAY_BROWSER

    def _draw_replay_overlay(self):
        """Draw replay indicator and progress."""
        if not self.renderer or not self.replay_player:
            return

    def _window_events(self):
        if not self.renderer:
            return ()
        events = self.renderer.process_events()
        if self.renderer.should_close:
            self.quit_requested = True
            if self.game_loop:
                self.game_loop.stop()
        return events

    def _on_frame_update(self, state: GameState):
        """Called every simulation frame during a match."""

        self.input_manager.poll(self._window_events())

        if self.input_manager.quit_requested:
            self.quit_requested = True
            if self.game_loop:
                self.game_loop.stop()
            return

        f10_key = self.input_manager.keyboard.is_key_pressed(0xffc7)
        if f10_key and not self._prev_f10_key:
            self.show_fps = not self.show_fps
            print(f"[DEBUG] FPS Display: {'ON' if self.show_fps else 'OFF'}")
        self._prev_f10_key = f10_key

        pause_key = self.input_manager.pause_requested
        if pause_key and not self._prev_pause_key:
            state.paused = not state.paused
            if state.paused:
                self.pause_menu_selection = 0
                print("[PAUSED] Navigate with arrows, Enter to select")
        self._prev_pause_key = pause_key

        if state.paused:
            self._handle_pause_menu_input(state)

        escape_key = self.input_manager.keyboard.is_key_pressed(0xff1b)
        if escape_key and not self._prev_escape_key:
            if state.paused:
                state.paused = False
        self._prev_escape_key = escape_key

        debug_key = self.input_manager.debug_toggle
        if debug_key and not self._prev_debug_key:
            if self.training_manager:
                new_mode = self.training_manager.cycle_hitbox_mode()
                print(f"[TRAINING] Hitbox Mode: {new_mode.name}")

                if self.renderer:
                    self.renderer.show_hitboxes = self.training_manager.hitbox_viz.show_hitboxes
                    self.renderer.show_hurtboxes = self.training_manager.hitbox_viz.show_hurtboxes
            else:
                self.show_hitboxes = not self.show_hitboxes
                self.show_hurtboxes = not self.show_hurtboxes
                if self.renderer:
                    self.renderer.show_hitboxes = self.show_hitboxes
                    self.renderer.show_hurtboxes = self.show_hurtboxes
        self._prev_debug_key = debug_key

        if self.training_manager:
            f1_key = self.input_manager.keyboard.is_key_pressed(0xffbe)
            if f1_key and not self._prev_f1_key:
                enabled = self.training_manager.toggle_cpu()
                print(f"[TRAINING] CPU: {'ON' if enabled else 'OFF'}")
            self._prev_f1_key = f1_key

            f2_key = self.input_manager.keyboard.is_key_pressed(0xffbf)
            if f2_key and not self._prev_f2_key:
                if self.training_manager.cpu_controller.state.enabled:
                    new_behavior = self.training_manager.cycle_cpu_behavior()
                    print(f"[TRAINING] CPU Behavior: {new_behavior.name}")
            self._prev_f2_key = f2_key

            f3_key = self.input_manager.keyboard.is_key_pressed(0xffc0)
            if f3_key and not self._prev_f3_key:
                enabled = self.training_manager.toggle_frame_data()
                print(f"[TRAINING] Frame Data: {'ON' if enabled else 'OFF'}")
            self._prev_f3_key = f3_key

            f4_key = self.input_manager.keyboard.is_key_pressed(0xffc1)
            if f4_key and not self._prev_f4_key:
                if self.training_manager.cpu_controller.state.enabled:
                    new_diff = self.training_manager.cycle_cpu_difficulty()
                    print(f"[TRAINING] CPU Difficulty: Lv{new_diff.value}")
            self._prev_f4_key = f4_key

            f5_key = self.input_manager.keyboard.is_key_pressed(0xffc2)
            if f5_key and not self._prev_f5_key:
                enabled = self.training_manager.toggle_infinite_jumps()
                print(f"[TRAINING] Infinite Jumps: {'ON' if enabled else 'OFF'}")
            self._prev_f5_key = f5_key

            f6_key = self.input_manager.keyboard.is_key_pressed(0xffc3)
            if f6_key and not self._prev_f6_key:
                enabled = self.training_manager.toggle_frame_advantage()
                print(f"[TRAINING] Frame Advantage Display: {'ON' if enabled else 'OFF'}")
            self._prev_f6_key = f6_key

            f7_key = self.input_manager.keyboard.is_key_pressed(0xffc4)
            if f7_key and not getattr(self, '_prev_f7_key', False):
                enabled = self.training_manager.toggle_input_history()
                print(f"[TRAINING] Input History: {'ON' if enabled else 'OFF'}")
            self._prev_f7_key = f7_key

            f8_key = self.input_manager.keyboard.is_key_pressed(0xffc5)
            if f8_key and not getattr(self, '_prev_f8_key', False):
                enabled = self.training_manager.toggle_move_list()
                print(f"[TRAINING] Move List: {'ON' if enabled else 'OFF'}")
            self._prev_f8_key = f8_key

            r_key = self.input_manager.keyboard.is_key_pressed(0x0072)
            if r_key and not self._prev_r_key:
                self.training_manager.reset_damage(state)
                print("[TRAINING] Damage reset to 0%")
            self._prev_r_key = r_key

            t_key = self.input_manager.keyboard.is_key_pressed(0x0074)
            if t_key and not self._prev_t_key:
                self.training_manager.reset_positions(state)
                print("[TRAINING] Positions reset")
            self._prev_t_key = t_key

        if not state.paused:
            for i, fighter in enumerate(state.fighters):
                if i == 1 and self.training_manager and self.training_manager.cpu_controller.state.enabled:
                    cpu_inputs = self.training_manager.get_cpu_inputs(
                        fighter, state.fighters[0], state.frame
                    )

                    self._apply_cpu_inputs(fighter, cpu_inputs, state.frame)
                else:
                    self.input_manager.update_fighter(fighter, state.frame)

            if self.replay_recorder and self.replay_recorder.is_recording:
                self.replay_recorder.record_frame(
                    state.fighters[0].input,
                    state.fighters[1].input
                )

            if self.training_manager and self.training_manager.show_input_history:
                for i, fighter in enumerate(state.fighters):
                    input_dict = {
                        'left': fighter.input.left if hasattr(fighter, 'input') and fighter.input else False,
                        'right': fighter.input.right if hasattr(fighter, 'input') and fighter.input else False,
                        'up': fighter.input.up if hasattr(fighter, 'input') and fighter.input else False,
                        'down': fighter.input.down if hasattr(fighter, 'input') and fighter.input else False,
                        'jump': fighter.input.jump if hasattr(fighter, 'input') and fighter.input else False,
                        'attack': fighter.input.attack if hasattr(fighter, 'input') and fighter.input else False,
                        'special': fighter.input.special if hasattr(fighter, 'input') and fighter.input else False,
                        'shield': fighter.input.shield if hasattr(fighter, 'input') and fighter.input else False,
                        'grab': fighter.input.grab if hasattr(fighter, 'input') and fighter.input else False,
                    }
                    self.training_manager.record_input_for_history(i, input_dict, state.frame)

            if self.training_manager:
                self.training_manager.update(state)

    def _apply_cpu_inputs(self, fighter: Fighter, inputs: dict, frame: int):
        """Apply CPU input dict to fighter (in place, so press detection keeps working)."""
        inp = fighter.input
        for key in ('left', 'right', 'up', 'down', 'jump', 'attack', 'special', 'shield', 'grab'):
            setattr(inp, key, bool(inputs.get(key, False)))

    def _on_render(self, state: GameState, *, present: bool = True):
        """Called when rendering a match frame."""
        if self.renderer:
            self.renderer.render(state, present=False)

            if self.training_manager:
                if self.renderer.themed:
                    import screens
                    screens.training_overlay(self.renderer.theme, state, self.training_manager, self.frame_count)
                else:
                    self.renderer.draw_training_mode_info(state, self.training_manager)

            if state.paused:
                self._draw_pause_overlay()

            if self.show_fps:
                self.renderer.draw_fps_counter(self.frame_times)
                self.renderer.draw_frame_graph(self.frame_times)

            if present:
                if self._present_at is not None:
                    delay = self._present_at - time.perf_counter()
                    if delay > 0:
                        time.sleep(delay)
                self.renderer.flip()

            if self.mode != GameMode.MATCH:
                self._window_events()

    def _handle_pause_menu_input(self, state: GameState):
        """Handle pause menu navigation input (Cycle 19)."""

        up_key = (self.input_manager.keyboard.is_key_pressed(0xff52) or
                  self.input_manager.keyboard.is_key_pressed(0x0077))
        if up_key and not self._prev_pause_up:
            self.pause_menu_selection = (self.pause_menu_selection - 1) % 3
            if self.audio:
                self.audio.play(SoundType.MENU_MOVE, 0.5)
        self._prev_pause_up = up_key

        down_key = (self.input_manager.keyboard.is_key_pressed(0xff54) or
                    self.input_manager.keyboard.is_key_pressed(0x0073))
        if down_key and not self._prev_pause_down:
            self.pause_menu_selection = (self.pause_menu_selection + 1) % 3
            if self.audio:
                self.audio.play(SoundType.MENU_MOVE, 0.5)
        self._prev_pause_down = down_key

        select_key = (self.input_manager.keyboard.is_key_pressed(0xff0d) or
                      self.input_manager.keyboard.is_key_pressed(0x0020) or
                      self.input_manager.keyboard.is_key_pressed(0x006a))
        if select_key and not self._prev_pause_select:
            if self.audio:
                self.audio.play(SoundType.MENU_SELECT, 0.7)
            self._execute_pause_menu_selection(state)
        self._prev_pause_select = select_key

    def _execute_pause_menu_selection(self, state: GameState):
        """Execute the selected pause menu option (Cycle 19)."""
        if self.pause_menu_selection == 0:
            state.paused = False
        elif self.pause_menu_selection == 1:
            if not self.skip_menus:
                self.menu_system.reset()
                self.menu_system.state = MenuState.CHARACTER_SELECT
                self.mode = GameMode.MENU
                if self.game_loop:
                    self.game_loop.stop()
            else:
                state.paused = False
        elif self.pause_menu_selection == 2:
            if not self.skip_menus:
                self.menu_system.reset()
                self.mode = GameMode.MENU
                if self.game_loop:
                    self.game_loop.stop()
            else:
                self.quit_requested = True
                if self.game_loop:
                    self.game_loop.stop()

    def _draw_pause_overlay(self):
        """Draw enhanced pause menu overlay (Cycle 19)."""
        if not self.renderer or not self.game_state:
            return

        if self.renderer.themed:
            import screens
            screens.pause(self.renderer.theme, self.game_state, self.saved_settings,
                          self.pause_menu_selection, self.frame_count)
            return

        center_x = self.renderer.width // 2
        center_y = self.renderer.height // 2

        box_w, box_h = 320, 280
        self.renderer.set_color_rgb(20, 20, 30)
        self.renderer.draw_rect(center_x - box_w//2, center_y - box_h//2, box_w, box_h, filled=True)

        self.renderer.set_color_rgb(100, 100, 120)
        self.renderer.draw_rect(center_x - box_w//2, center_y - box_h//2, box_w, box_h, filled=False)

        self.renderer.set_color('white')
        self.renderer.draw_text(center_x - 35, center_y - 110, "PAUSED")

        match_time = self.game_state.frame / 60
        minutes = int(match_time // 60)
        seconds = int(match_time % 60)
        self.renderer.set_color_rgb(150, 150, 150)
        self.renderer.draw_text(center_x - 50, center_y - 80, f"Time: {minutes}:{seconds:02d}")

        if self.saved_settings:
            stocks_text = f"Stocks: {self.saved_settings.stock_count}"
            time_text = f"Time: {'None' if self.saved_settings.time_limit == 0 else f'{self.saved_settings.time_limit} min'}"
            self.renderer.set_color_rgb(120, 120, 140)
            self.renderer.draw_text(center_x - 60, center_y - 60, stocks_text)
            self.renderer.draw_text(center_x + 30, center_y - 60, time_text)

        options = [
            ("Resume", 100, 255, 100),
            ("Character Select", 100, 200, 255),
            ("Return to Title", 255, 100, 100),
        ]

        for i, (text, r, g, b) in enumerate(options):
            y_pos = center_y - 20 + i * 40

            if i == self.pause_menu_selection:
                self.renderer.set_color_rgb(60, 60, 80)
                self.renderer.draw_rect(center_x - 100, y_pos - 5, 200, 30, filled=True)

                self.renderer.set_color_rgb(255, 255, 100)
                self.renderer.draw_text(center_x - 95, y_pos, ">")

                self.renderer.set_color_rgb(r, g, b)
            else:
                self.renderer.set_color_rgb(r // 2, g // 2, b // 2)

            self.renderer.draw_text(center_x - 70, y_pos, text)

        self.renderer.set_color_rgb(100, 100, 100)
        self.renderer.draw_text(center_x - 90, center_y + 110, "Arrow/WASD + Enter")

    def _on_match_end(self, state: GameState):
        """Called when match ends."""
        if state.winner is not None:
            print(f"\n=== PLAYER {state.winner + 1} WINS! ===")
        else:
            print("\n=== DRAW! ===")

        print(f"Match lasted {state.frame} frames ({state.frame / 60:.1f} seconds)")
        for i, f in enumerate(state.fighters):
            print(f"Player {i + 1}: {f.stocks} stocks, {f.damage_percent:.1f}% damage")
            print(f"  Max combo: {state.max_combos[i]}")

        self._end_match()

    def _on_hit(self, attacker, defender, hitbox, contact_x, contact_y, knockback_magnitude):
        """Called when an attack hits a fighter."""
        if self.renderer:
            self.renderer.add_hit_effect(
                x=contact_x,
                y=contact_y,
                knockback_magnitude=knockback_magnitude,
                angle=hitbox.angle,
                attacker_color=self.renderer.impact_color(attacker),
                damage=hitbox.damage
            )

            self.renderer.add_damage_flash(defender)

            if self.training_mode and self.training_manager:
                self.training_manager.record_hit(
                    attacker, defender, hitbox, contact_x, contact_y,
                    game_frame=self.game_state.frame if self.game_state else 0
                )

                adv_display = self.training_manager.get_frame_advantage_display()
                if adv_display:
                    x, y, text, color = adv_display
                    advantage = self.training_manager.frame_advantage.advantage_frames
                    self.renderer.add_frame_advantage_effect(contact_x, contact_y - 40, advantage)

                self.training_manager.record_collision(
                    contact_x, contact_y,
                    self.game_state.frame if self.game_state else 0
                )

                attacker_id = attacker.player_id if hasattr(attacker, 'player_id') else 0
                self.training_manager.record_combo_hit(
                    attacker_id, hitbox.damage, (contact_x, contact_y)
                )

        if self.audio_callbacks:
            self.audio_callbacks.on_hit(attacker, defender, hitbox, contact_x, contact_y,
                                        knockback_magnitude)

        gamepad_mgr = get_gamepad_manager()

        gamepad_mgr.rumble_on_hit(defender.player_id, knockback_magnitude)

        gamepad_mgr.rumble_on_attack_connect(attacker.player_id, hitbox.damage)

    def _on_projectile_hit(self, projectile, defender, contact_x, contact_y, knockback_magnitude):
        """Called when a projectile hits a fighter."""
        if self.renderer:
            self.renderer.add_hit_effect(
                x=contact_x,
                y=contact_y,
                knockback_magnitude=knockback_magnitude,
                angle=projectile.hitbox.angle,
                attacker_color=projectile.color,
                damage=projectile.hitbox.damage
            )

            self.renderer.add_damage_flash(defender)

            if self.training_mode and self.training_manager:
                attacker_id = projectile.owner_id if hasattr(projectile, 'owner_id') else 0
                self.training_manager.record_combo_hit(
                    attacker_id, projectile.hitbox.damage, (contact_x, contact_y)
                )

        if self.audio_callbacks:
            self.audio_callbacks.on_projectile_hit(projectile, defender, contact_x, contact_y,
                                                   knockback_magnitude)

        gamepad_mgr = get_gamepad_manager()
        gamepad_mgr.rumble_on_hit(defender.player_id, knockback_magnitude)

    def _on_reflect(self, projectile, reflector, x, y):
        """Called when a projectile is reflected."""
        if self.renderer:
            self.renderer.add_reflect_effect(x, y)

        if self.audio_callbacks:
            self.audio_callbacks.on_reflect(projectile, reflector, x, y)

    def _play_char_preview(self, char_name: str):
        """Cycle 18: Play character-specific preview sound on cursor move."""
        if self.audio and self.audio.sound_library:
            sound_type = self.audio.sound_library.get_character_preview_sound(char_name)
            if sound_type:
                self.audio.play(sound_type, 0.6)
            else:
                self.audio.play(SoundType.MENU_MOVE, 0.5)

    def _play_char_lock(self, char_name: str):
        """Cycle 18: Play character lock confirmation sound."""
        if self.audio:
            self.audio.play(SoundType.CHAR_LOCK, 0.7)

    def _on_land(self, fighter, x, y):
        """Called when a fighter lands."""
        if self.renderer:
            self.renderer.add_landing_dust(x, y + FOOT_OFFSET)

        if self.audio_callbacks:
            self.audio_callbacks.on_land(fighter, x, y)

    def _on_dodge(self, fighter, dodge_type):
        """Called when a fighter starts a dodge (Cycle 9)."""

        if self.audio_callbacks:
            self.audio_callbacks.on_dodge(fighter)

    def _match_tick(self):
        loop = self.game_loop
        if loop is None:
            self.mode = GameMode.MENU
            return
        if loop.on_frame_update:
            loop.on_frame_update(loop.state)
        if self.quit_requested or self.mode != GameMode.MATCH:
            return
        if not loop.step():
            if self.mode == GameMode.MATCH:
                self._end_match()
        elif loop.on_render:
            loop.on_render(loop.state)

    def run(self, max_frames: int = 0):
        """Run the game main loop."""
        print("\n=== STICK FIGURE FIGHTER ===")
        print(f"Display: {self.display_name}")
        print(f"Headless: {self.headless}")

        if not self.headless:
            print("\nControls:")
            print("  P1: WASD + Space/J/K/L")
            print("  P2: Arrows + Enter/Numpad 1,2,3")
            print("  P: Pause | Tab: Hitboxes | ESC: Quit")

        print("\nStarting game...\n")

        self._prev_left_key = False
        self._prev_right_key = False
        self._prev_confirm_key = False

        # Prior art: Nystrom (2014) Game Loop, Fiedler (2004) fixed timestep.
        # PS1 schedules the existing match tick and one composed present on a monotonic deadline.
        # Unverified — lead to check "Nystrom game loop sleep", "Fiedler fix your timestep".
        period = CONFIG.frame_time
        deadline = time.perf_counter()
        try:
            while not self.quit_requested:
                self.frame_count += 1

                current_time = time.perf_counter()
                frame_time_ms = (current_time - self.last_frame_time) * 1000
                self.last_frame_time = current_time
                self.frame_times.append(frame_time_ms)
                if len(self.frame_times) > 60:
                    self.frame_times.pop(0)

                # F9: cycle visual theme (menus and matches)
                f9_key = self.input_manager.keyboard.is_key_pressed(0xffc6)  # XK_F9
                if f9_key and not self._prev_f9_key and self.renderer:
                    name = self.menu_system.cycle_theme(1)
                    self.menu_system.settings_manager.save()
                    print(f"[THEME] {name}")
                self._prev_f9_key = f9_key

                if self.mode == GameMode.MENU:
                    self._handle_menu_input()
                elif self.mode == GameMode.COUNTDOWN:
                    self._handle_countdown()
                elif self.mode == GameMode.MATCH:
                    self._match_tick()
                elif self.mode == GameMode.RESULTS:
                    self._handle_results_input()
                elif self.mode == GameMode.REPLAY_BROWSER:
                    self._handle_replay_browser()
                elif self.mode == GameMode.REPLAY_PLAYBACK:
                    self._handle_replay_playback()

                if self.quit_requested or (max_frames > 0 and self.frame_count >= max_frames):
                    break
                # Prior art — Google Choreographer (2012), Frame Pacing (2018), offset scheduling.
                # PS1 splits one frame period at the input boundary. Unverified — lead to check "Swappy frame offsets".
                now = time.perf_counter()
                if self.mode == GameMode.MATCH and self.renderer:
                    if self._present_at is None or now - self._present_at > period / 2:
                        self._present_at = now
                    self._present_at += period
                    deadline = self._present_at - period / 2
                else:
                    self._present_at = None
                    deadline = max(now, deadline + period)
                if deadline > now:
                    time.sleep(deadline - now)

        except KeyboardInterrupt:
            print("\nGame interrupted.")
        finally:
            self._present_at = None

        return self.game_state

    def _on_theme_changed(self, name: str):
        if self.renderer:
            self.renderer.set_theme(name)
            if self.game_state:
                self.renderer.prepare_stage(self.game_state.stage)

    def cleanup(self):
        """Clean up resources."""

        if self.audio:
            self.audio.cleanup()

        if self.input_manager:
            self.input_manager.close()
        if self.renderer:
            self.renderer.close()

def run_training_match(num_frames: int = 3600) -> dict:
    """Run a headless match with random inputs for testing ML integration."""
    import numpy as np

    game = create_game()

    def random_input(state: GameState, player_id: int) -> InputState:
        """Generate random inputs for testing."""
        inp = InputState()
        r = np.random.random

        if r() < 0.3:
            inp.left = True
        elif r() < 0.6:
            inp.right = True

        if r() < 0.1:
            inp.up = True
            inp.jump = True
        elif r() < 0.15:
            inp.down = True

        if r() < 0.15:
            inp.attack = True

        return inp

    final_state = run_headless_match(game, random_input, max_frames=num_frames)

    return {
        'frames': final_state.frame,
        'winner': final_state.winner,
        'p1_stocks': final_state.fighters[0].stocks,
        'p2_stocks': final_state.fighters[1].stocks,
        'p1_damage': final_state.fighters[0].damage_percent,
        'p2_damage': final_state.fighters[1].damage_percent,
    }

def benchmark_headless(num_matches: int = 10, frames_per_match: int = 3600):
    """Benchmark headless simulation speed."""
    import numpy as np

    print(f"\nBenchmarking {num_matches} matches, {frames_per_match} frames each...")

    total_frames = 0
    start_time = time.time()

    for i in range(num_matches):
        result = run_training_match(frames_per_match)
        total_frames += result['frames']

        if (i + 1) % 5 == 0:
            elapsed = time.time() - start_time
            fps = total_frames / elapsed
            print(f"Match {i + 1}/{num_matches} - {fps:.0f} frames/sec")

    elapsed = time.time() - start_time
    avg_fps = total_frames / elapsed

    print(f"\n=== Benchmark Results ===")
    print(f"Total frames: {total_frames}")
    print(f"Total time: {elapsed:.2f}s")
    print(f"Average speed: {avg_fps:.0f} frames/sec")
    print(f"Real-time multiple: {avg_fps / 60:.1f}x")

def test_ml_interface():
    """Test the ML observation and action interface."""
    import numpy as np

    print("\n=== Testing ML Interface ===\n")

    game = create_game()

    obs = get_observation(game, player_id=0)
    print(f"Observation shape: {obs.shape}")
    print(f"Observation (first 10): {obs[:10]}")

    for i in range(10):
        inp = get_action_from_index(i)
        actions = []
        if inp.left: actions.append('L')
        if inp.right: actions.append('R')
        if inp.up: actions.append('U')
        if inp.down: actions.append('D')
        if inp.jump: actions.append('Jump')
        if inp.attack: actions.append('Attack')
        print(f"Action {i}: {' '.join(actions) if actions else 'None'}")

    print("\nML interface OK!")

def quick_test():
    """Run a quick test to verify the game works."""
    print("\n=== Quick Test ===\n")

    print("1. Creating game state...")
    game = create_game()
    assert len(game.fighters) == 2
    assert game.stage is not None
    print("   OK - Game state created")

    print("2. Testing physics simulation...")
    loop = GameLoop(game, headless=True)
    for _ in range(60):
        loop.step()
    assert game.frame == 60
    print("   OK - Physics simulation works")

    print("3. Testing headless match...")
    import numpy as np

    game2 = create_game()
    def test_input(state, pid):
        inp = InputState()
        inp.right = np.random.random() > 0.5
        inp.attack = np.random.random() > 0.9
        return inp

    final = run_headless_match(game2, test_input, max_frames=300)
    assert final.frame > 0
    print(f"   OK - Headless match ran {final.frame} frames")

    print("4. Testing ML observation...")
    obs = get_observation(game2, 0)
    assert obs.shape[0] == 21
    print(f"   OK - Observation shape: {obs.shape}")

    print("5. Testing menu system...")
    from menu_system import MenuSystem
    menu = MenuSystem()
    assert menu.state.name == "TITLE" or menu.state.name == "CHARACTER_SELECT"
    print("   OK - Menu system initialized")

    print("\n=== All Tests Passed! ===\n")

def main():
    parser = argparse.ArgumentParser(description="Stick Figure Fighter")
    parser.add_argument('--display', type=str, default=os.environ.get('DISPLAY', ':0'),
                       help='X11 display (default: $DISPLAY, else :0)')
    parser.add_argument('--headless', action='store_true',
                       help='Run in headless mode (no rendering)')
    parser.add_argument('--quick', action='store_true',
                       help='Skip menus and start a quick match')
    parser.add_argument('--stage', type=str, default='battlefield',
                       choices=['battlefield', 'final_destination'],
                       help='Stage to play on')
    parser.add_argument('--p1', type=str, default=None,
                       choices=['RUSH', 'ZONE', 'GRAB', 'FLEX'],
                       help='P1 character (default: FLEX)')
    parser.add_argument('--p2', type=str, default=None,
                       choices=['RUSH', 'ZONE', 'GRAB', 'FLEX'],
                       help='P2 character (default: FLEX)')
    parser.add_argument('--test', action='store_true',
                       help='Run quick test')
    parser.add_argument('--benchmark', action='store_true',
                       help='Run headless benchmark')
    parser.add_argument('--ml-test', action='store_true',
                       help='Test ML interface')
    parser.add_argument('--max-frames', type=int, default=0,
                       help='Maximum frames (0 = no limit)')
    parser.add_argument('--training', action='store_true',
                       help='Start in training mode with CPU opponent')
    art = parser.add_mutually_exclusive_group()
    art.add_argument('--sprites', '--use-sprites', dest='use_sprites', action='store_true', default=None,
                     help='Use PS1 eight-frame sprites instead of the stick figures')
    art.add_argument('--procedural', dest='use_sprites', action='store_false',
                     help='Use the procedural line renderer')
    parser.add_argument('--robots', dest='pose_source', action='store_const', const='gait', default=None,
                        help='Arena look with the PS5 robot fighters instead of the stick figures')
    parser.add_argument('--ps3-animator', dest='pose_source', action='store_const', const='animator',
                        help="The robot fighters posed by PS3's Animator instead of the PS5 gait")

    args = parser.parse_args()

    if args.test:
        quick_test()
        return

    if args.benchmark:
        benchmark_headless()
        return

    if args.ml_test:
        test_ml_interface()
        return

    skip_menus = args.quick or args.headless or args.p1 or args.p2 or args.training

    game = StickFighterGame(
        display_name=args.display,
        headless=args.headless,
        skip_menus=skip_menus,
        stage_name=args.stage,
        p1_character=args.p1,
        p2_character=args.p2,
        training_mode=args.training,
        use_sprites=args.use_sprites,
        pose_source=args.pose_source,
    )

    try:
        game.run(max_frames=args.max_frames)
    finally:
        game.cleanup()

if __name__ == "__main__":
    main()

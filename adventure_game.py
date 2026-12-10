"""A small, self-contained command-line mystery adventure."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class Choice:
    """A numbered action and the scene it leads to."""

    text: str
    destination: str
    item_gain: Optional[str] = None
    clues_gain: int = 0
    hp_change: int = 0
    requires_item: Optional[str] = None
    requires_clues: int = 0
    failure_destination: Optional[str] = None
    failure_text: str = ""


@dataclass(frozen=True)
class Scene:
    """A story location with three numbered choices."""

    title: str
    description: str
    choices: tuple[Choice, Choice, Choice]
    ending: Optional[str] = None


@dataclass
class GameState:
    """The player's progress for one playthrough."""

    inventory: set[str] = field(default_factory=set)
    hp: int = 3
    clues: int = 0


SCENES: dict[str, Scene] = {
    "foyer": Scene(
        "The Silent Foyer",
        "You wake in the sealed Halcyon Research Institute. The lights flicker, and a recorded voice repeats: 'Containment breach.'",
        (
            Choice("Search the reception desk", "archives", item_gain="keycard", clues_gain=1),
            Choice("Try the locked security door", "security", requires_item="keycard", failure_destination="corridor", failure_text="The reader flashes red. You need a keycard."),
            Choice("Slip through the half-open service hatch", "maintenance"),
        ),
    ),
    "archives": Scene(
        "The Flooded Archives",
        "Water laps at rows of ruined files. A hand-drawn map is pinned beside a cabinet marked NIGHT SHIFT.",
        (
            Choice("Inspect the map and take the note", "corridor", item_gain="note", clues_gain=1),
            Choice("Search the cabinet for a flashlight", "maintenance", item_gain="flashlight"),
            Choice("Follow a trail of wet footprints", "security", clues_gain=1),
        ),
    ),
    "maintenance": Scene(
        "Maintenance Bay",
        "A generator rattles in the dark. An open tool locker and a narrow drainage passage are nearby.",
        (
            Choice("Search the tool locker", "archives", item_gain="flashlight"),
            Choice("Pry open the generator panel", "security", hp_change=-1, clues_gain=1),
            Choice("Crawl into the drainage passage", "tunnel", requires_item="flashlight", failure_destination="tunnel", failure_text="You crawl blindly through sharp debris and lose 1 HP.", hp_change=-1),
        ),
    ),
    "corridor": Scene(
        "The Observation Corridor",
        "Behind the glass, every lab is empty—except for a chair facing the wall. A draft comes from a service tunnel.",
        (
            Choice("Swipe into the control room", "security", requires_item="keycard", failure_destination="maintenance", failure_text="The reader stays dark. You need a keycard."),
            Choice("Compare your note with the wall markings", "archives", clues_gain=1),
            Choice("Follow the cold draft", "tunnel"),
        ),
    ),
    "security": Scene(
        "Security Control",
        "A console shows the emergency exit sealed. Its screen also contains a tampered log: someone locked the institute from inside.",
        (
            Choice("Override the exit and leave", "good_ending", requires_item="keycard", failure_destination="bad_ending", failure_text="Without a keycard the override shorts out, sealing the room."),
            Choice("Reconstruct the access log", "secret_ending", requires_item="note", requires_clues=2, failure_destination="bad_ending", failure_text="The evidence is incomplete. The console triggers a lockdown."),
            Choice("Pull the emergency alarm", "bad_ending"),
        ),
    ),
    "tunnel": Scene(
        "The Service Tunnel",
        "The tunnel forks at a rusted ladder and a steel door bearing the institute's old sunburst emblem.",
        (
            Choice("Climb the ladder to the outside", "good_ending", requires_item="flashlight", failure_destination="bad_ending", failure_text="In the dark you miss a rung and fall into the flooded shaft."),
            Choice("Open the sunburst door", "secret_ending", requires_item="note", requires_clues=2, failure_destination="bad_ending", failure_text="The door demands a code you cannot infer. The tunnel seals behind you."),
            Choice("Wade through the flooded branch", "corridor", hp_change=-1),
        ),
    ),
    "good_ending": Scene(
        "Ending: Dawn",
        "The override releases the outer doors. You escape into the morning air with enough evidence to expose the institute's cover-up.",
        (Choice("The story is over", "good_ending"),) * 3,
        ending="good",
    ),
    "bad_ending": Scene(
        "Ending: Containment",
        "The lockdown seals every exit. The institute's lights go dark, and the truth remains buried inside.",
        (Choice("The story is over", "bad_ending"),) * 3,
        ending="bad",
    ),
    "secret_ending": Scene(
        "Ending: The Real Experiment",
        "Your clues reveal the lock was designed to protect the world from what the institute found. You transmit the complete log and open a hidden evacuation route—turning a mystery into a warning.",
        (Choice("The story is over", "secret_ending"),) * 3,
        ending="secret",
    ),
}


def display_status(state: GameState) -> None:
    """Show the player's current health, clues, and inventory."""
    inventory = ", ".join(sorted(state.inventory)) if state.inventory else "empty"
    print(f"\nHP: {state.hp} | Clues: {state.clues} | Inventory: {inventory}")


def get_choice(choice_count: int) -> Optional[int]:
    """Read a numbered choice, retrying on invalid input."""
    while True:
        try:
            answer = input(f"Choose 1-{choice_count}: ").strip()
        except EOFError:
            print("\nInput closed. Thanks for playing!")
            return None
        if answer.isdigit() and 1 <= int(answer) <= choice_count:
            return int(answer) - 1
        print(f"Please enter a number from 1 to {choice_count}.")


def play_game() -> None:
    """Run one complete adventure."""
    state = GameState()
    current_scene = "foyer"

    while True:
        scene = SCENES[current_scene]
        print(f"\n=== {scene.title} ===\n{scene.description}")
        if scene.ending:
            print(f"\nEnding reached: {scene.ending.title()}.")
            return

        display_status(state)
        for number, choice in enumerate(scene.choices, start=1):
            print(f"  {number}. {choice.text}")
        selected = get_choice(len(scene.choices))
        if selected is None:
            return

        choice = scene.choices[selected]
        missing_item = choice.requires_item and choice.requires_item not in state.inventory
        missing_clues = state.clues < choice.requires_clues
        if missing_item or missing_clues:
            print(choice.failure_text or "You don't have what you need for that.")
            if choice.failure_destination:
                current_scene = choice.failure_destination
                # The failed maintenance crawl still costs health.
                if current_scene == "tunnel" and choice.hp_change < 0:
                    state.hp = max(0, state.hp + choice.hp_change)
                    if state.hp == 0:
                        current_scene = "bad_ending"
                continue
            continue

        if choice.item_gain:
            state.inventory.add(choice.item_gain)
            print(f"You found: {choice.item_gain}.")
        state.clues += choice.clues_gain
        state.hp += choice.hp_change
        if choice.hp_change < 0:
            print(f"You lose {-choice.hp_change} HP.")
        if state.hp <= 0:
            current_scene = "bad_ending"
        else:
            current_scene = choice.destination


def ask_replay() -> bool:
    """Ask whether to start another game; handle unexpected input gracefully."""
    while True:
        try:
            answer = input("Play again? (y/n): ").strip().lower()
        except EOFError:
            print()
            return False
        if answer in {"y", "yes"}:
            return True
        if answer in {"n", "no"}:
            return False
        print("Please enter y or n.")


def main() -> None:
    """Play until the player chooses not to replay."""
    print("HALCYON: A Choose Your Own Adventure")
    while True:
        play_game()
        if not ask_replay():
            print("Thanks for playing!")
            break


if __name__ == "__main__":
    main()

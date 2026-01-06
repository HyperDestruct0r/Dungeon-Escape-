import curses
import random

# Initial room settings
ROOM_WIDTH = 6
ROOM_HEIGHT = 6
MAX_ROOM_WIDTH = 25
MAX_ROOM_HEIGHT = 15

def intro_screen(stdscr):
    stdscr.clear()
    height, width = stdscr.getmaxyx()

    # Title
    title = "️  Dungeon️ Escape!!! "
    stdscr.addstr(2, (width - len(title)) // 2, title, curses.A_BOLD)

    # Game instructions
    instructions = [
        "Welcome to Dungeon Escape!",
        "",
        "Your goal: Navigate through the dungeon and reach the exit 'E' in each room.",
        "Controls:",
        "  W - Move Up",
        "  S - Move Down",
        "  A - Move Left",
        "  D - Move Right",
        "",
        "Beware of walls '#'! You cannot walk through them.",
        "Hard rooms may appear more frequently as you progress.",
        "",
        "Press ENTER to start the game!"
    ]

    # Print instructions centered horizontally
    start_y = 5
    for i, line in enumerate(instructions):
        stdscr.addstr(start_y + i, (width - len(line)) // 2, line)

    stdscr.refresh()

    # Wait for ENTER key
    while True:
        key = stdscr.getkey()
        if key == '\n':
            break


def carve_path(room, start_y, start_x, end_y, end_x):
    """Carve a guaranteed 4-directional path and return path cells."""
    y, x = start_y, start_x
    path_cells = [(y, x)]
    room[y][x] = '.'

    while (y, x) != (end_y, end_x):
        directions = []
        if x < end_x:
            directions.append((0, 1))
        elif x > end_x:
            directions.append((0, -1))
        if y < end_y:
            directions.append((1, 0))
        elif y > end_y:
            directions.append((-1, 0))

        dy, dx = random.choice(directions)
        y += dy
        x += dx
        room[y][x] = '.'
        path_cells.append((y, x))

    room[end_y][end_x] = 'E'
    return path_cells

def generate_room(level, width, height):
    """Generates a random room with guaranteed path and adaptive difficulty."""
    # Determine hard room frequency
    if width < MAX_ROOM_WIDTH or height < MAX_ROOM_HEIGHT:
        hard_room_interval = 5
    else:
        if level < 10:
            hard_room_interval = 3
        elif level < 20:
            hard_room_interval = 2
        else:
            hard_room_interval = 1

    # Decide if this is a special room
    special_room = (level % hard_room_interval == 0)

    # Set room type
    if special_room:
        room_type = random.choice(['easy', 'hard'])
    else:
        room_type = 'normal'

    # Create empty room
    room = [['.' for _ in range(width)] for _ in range(height)]

    # Add walls around edges
    for y in range(height):
        for x in range(width):
            if y == 0 or y == height-1 or x == 0 or x == width-1:
                room[y][x] = '#'

    # Place player and exit
    if room_type == 'hard':
        corners = [(1,1), (1,width-2), (height-2,1), (height-2,width-2)]
        player_y, player_x = random.choice(corners)
        exit_y, exit_x = height-1-player_y, width-1-player_x
    else:
        while True:
            player_y = random.randint(1, height-2)
            player_x = random.randint(1, width-2)
            if room[player_y][player_x] == '.':
                break
        while True:
            exit_y = random.randint(1, height-2)
            exit_x = random.randint(1, width-2)
            if (exit_y, exit_x) != (player_y, player_x):
                break

    # Carve guaranteed orthogonal path
    path_cells = carve_path(room, player_y, player_x, exit_y, exit_x)

    # Base number of internal walls
    inner_cells = (width-2)*(height-2)
    if room_type == 'easy':
        num_walls = random.randint(max(1, inner_cells//10), max(1, inner_cells//5))
    elif room_type == 'hard':
        num_walls = random.randint(inner_cells//2, int(inner_cells*0.7))
    else:
        base_min = inner_cells//5 + level
        base_max = inner_cells//2 + level
        num_walls = random.randint(base_min, base_max)

    # Add random walls avoiding guaranteed path
    empty_spaces = [(y, x) for y in range(1, height-1)
                    for x in range(1, width-1)
                    if room[y][x] == '.' and (y, x) not in path_cells]

    for _ in range(min(num_walls, len(empty_spaces))):
        y, x = random.choice(empty_spaces)
        room[y][x] = '#'
        empty_spaces.remove((y, x))

    return room, room_type, player_y, player_x

def draw_room(stdscr, room, player_y, player_x, room_num, room_type):
    stdscr.clear()
    stdscr.addstr(0, 0, f"Dungeon Escape - Room {room_num} ({room_type})", curses.A_BOLD)
    for y, row in enumerate(room):
        for x, ch in enumerate(row):
            if y == player_y and x == player_x:
                stdscr.addch(y+1, x, '@', curses.color_pair(1) | curses.A_BOLD)
            elif room[y][x] == 'E':
                stdscr.addch(y+1, x, 'E', curses.color_pair(2) | curses.A_BOLD)
            else:
                stdscr.addch(y+1, x, ch, curses.color_pair(3))
    stdscr.refresh()

def main(stdscr):
    curses.curs_set(0)
    curses.start_color()
    curses.init_pair(1, curses.COLOR_YELLOW, curses.COLOR_BLACK)  # Player
    curses.init_pair(2, curses.COLOR_GREEN, curses.COLOR_BLACK)   # Exit
    curses.init_pair(3, curses.COLOR_WHITE, curses.COLOR_BLACK)   # Walls/floor

    intro_screen(stdscr)  # Show intro

    room_num = 1
    width, height = ROOM_WIDTH, ROOM_HEIGHT
    room, room_type, player_y, player_x = generate_room(room_num, width, height)

    while True:
        draw_room(stdscr, room, player_y, player_x, room_num, room_type)
        key = stdscr.getkey().lower()
        new_y, new_x = player_y, player_x

        if key == 'w': new_y -= 1
        elif key == 's': new_y += 1
        elif key == 'a': new_x -= 1
        elif key == 'd': new_x += 1
        elif key == 'q': break  # Quit

        # Move player if not wall
        if room[new_y][new_x] != '#':
            player_y, player_x = new_y, new_x

        # Check if reached exit
        if room[player_y][player_x] == 'E':
            room_num += 1
            # Increase room size every 1–2 levels
            if room_num % 2 == 0:
                width = min(width+1, MAX_ROOM_WIDTH)
                height = min(height+1, MAX_ROOM_HEIGHT)
            room, room_type, player_y, player_x = generate_room(room_num, width, height)

curses.wrapper(main)

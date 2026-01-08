import curses
import random
import time
import heapq

# =========================
# Constants
# =========================
ROOM_WIDTH = 6
ROOM_HEIGHT = 6
MAX_ROOM_WIDTH = 25
MAX_ROOM_HEIGHT = 15
MAX_LEVEL = 50

SPIKE = '^'
SLOW = '~'

# =========================
# Monster Class
# =========================
class Monster:
    def __init__(self, y, x):
        self.y = y
        self.x = x
        self.path = []
        self.next_dup = time.time() + 15

    def move(self, room, py, px):
        self.path = astar(room, (self.y, self.x), (py, px))
        if self.path:
            self.y, self.x = self.path[0]

# =========================
# Fog
# =========================
def is_fog_room(level):
    return level >= 15 and level % 5 == 0

def get_fog_radius(level):
    if level < 15: return 999
    occurrences = (level - 15) // 5 + 1
    return max(3, 6 - (occurrences // 2))

# =========================
# A* Pathfinding
# =========================
def astar(room, start, goal):
    h = lambda a,b: abs(a[0]-b[0]) + abs(a[1]-b[1])
    open_set = []
    heapq.heappush(open_set, (0, start))
    came_from = {}
    g_score = {start: 0}

    while open_set:
        _, current = heapq.heappop(open_set)
        if current == goal:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.reverse()
            return path

        for dy, dx in [(-1,0),(1,0),(0,-1),(0,1)]:
            ny, nx = current[0]+dy, current[1]+dx
            if 0<=ny<len(room) and 0<=nx<len(room[0]) and room[ny][nx] != '#':
                neighbor = (ny,nx)
                tentative = g_score[current] + 1
                if neighbor not in g_score or tentative < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative
                    f = tentative + h(neighbor, goal)
                    heapq.heappush(open_set, (f, neighbor))
    return []

# =========================
# Path Carving (Orthogonal)
# =========================
def carve_path(room, sy, sx, ey, ex):
    y, x = sy, sx
    path = [(y,x)]
    while (y,x) != (ey,ex):
        if x < ex: dx = 1
        elif x > ex: dx = -1
        else: dx = 0

        if y < ey: dy = 1
        elif y > ey: dy = -1
        else: dy = 0

        if random.choice([True, False]):
            x += dx
        else:
            y += dy

        room[y][x] = '.'
        path.append((y,x))
    return path

# =========================
# Room Generation (FIXED)
# =========================
def generate_room(level, width, height):
    room = [['#' for _ in range(width)] for _ in range(height)]

    # Fill inside with floor
    for y in range(1, height-1):
        for x in range(1, width-1):
            room[y][x] = '.'

    # Player + Exit in opposite corners
    corners = [(1,1),(1,width-2),(height-2,1),(height-2,width-2)]
    py, px = random.choice(corners)
    ey, ex = height-1-py, width-1-px

    # Carve guaranteed path
    path_cells = carve_path(room, py, px, ey, ex)
    room[ey][ex] = 'E'

    # Add internal walls (SAFE)
    inner_cells = [(y,x) for y in range(1,height-1) for x in range(1,width-1)
                   if room[y][x]=='.' and (y,x) not in path_cells]

    density = 0.2 + min(0.3, level*0.01)
    walls_to_add = int(len(inner_cells) * density)

    for _ in range(walls_to_add):
        if not inner_cells: break
        y,x = random.choice(inner_cells)
        room[y][x] = '#'
        inner_cells.remove((y,x))

    # Hazards every 5 levels
    if level >= 5 and level % 5 == 0:
        hazard_cells = [(y,x) for y in range(1,height-1) for x in range(1,width-1)
                        if room[y][x]=='.' and (y,x) not in path_cells]
        for _ in range(max(1,len(hazard_cells)//12)):
            if not hazard_cells: break
            y,x = random.choice(hazard_cells)
            room[y][x] = SPIKE
            hazard_cells.remove((y,x))
        for _ in range(max(1,len(hazard_cells)//14)):
            if not hazard_cells: break
            y,x = random.choice(hazard_cells)
            room[y][x] = SLOW
            hazard_cells.remove((y,x))

    # Monsters in fog levels 25+
    monsters = []
    if level >= 25 and is_fog_room(level):
        count = max(1, (width*height)//60)
        for _ in range(count):
            while True:
                y,x = random.randint(1,height-2), random.randint(1,width-2)
                if room[y][x]=='.' and (y,x)!=(py,px):
                    monsters.append(Monster(y,x))
                    break

    return room, py, px, monsters

# =========================
# Drawing
# =========================
def draw_room(stdscr, room, py, px, monsters, level, start_time):
    stdscr.clear()
    elapsed = int(time.time()-start_time)
    mins, secs = divmod(elapsed,60)

    stdscr.addstr(0,0,f"Level {level}/{MAX_LEVEL} | Time {mins:02}:{secs:02} | Q quit", curses.A_BOLD)

    fog = is_fog_room(level)
    fog_radius = get_fog_radius(level)

    for y,row in enumerate(room):
        for x,ch in enumerate(row):
            draw_y = y+1
            dist = max(abs(y-py), abs(x-px))

            if fog and dist > fog_radius:
                stdscr.addch(draw_y,x,' ')
                continue

            if (y,x)==(py,px):
                stdscr.addch(draw_y,x,'@',curses.color_pair(2)|curses.A_BOLD)
            elif ch=='#':
                stdscr.addch(draw_y,x,'#',curses.color_pair(1))
            elif ch=='E':
                stdscr.addch(draw_y,x,'E',curses.color_pair(3)|curses.A_BOLD)
            elif ch==SPIKE:
                stdscr.addch(draw_y,x,SPIKE,curses.color_pair(4))
            elif ch==SLOW:
                stdscr.addch(draw_y,x,SLOW,curses.color_pair(5))
            else:
                stdscr.addch(draw_y,x,'.',curses.color_pair(8))

    for m in monsters:
        if not fog or max(abs(m.y-py),abs(m.x-px)) <= fog_radius:
            stdscr.addch(m.y+1,m.x,'M',curses.color_pair(6)|curses.A_BOLD)

    stdscr.refresh()

# =========================
# Intro
# =========================
def intro(stdscr):
    stdscr.clear()
    h,w = stdscr.getmaxyx()
    lines = [
        "DUNGEON ESCAPE",
        "",
        "Reach the exit (E).",
        "Avoid spikes (^). Slow tiles (~) delay you.",
        "Fog hides enemies.",
        "",
        "WASD to move, Q to quit",
        "",
        "Press ENTER to start"
    ]
    for i,line in enumerate(lines):
        stdscr.addstr(h//2-len(lines)//2+i, w//2-len(line)//2, line, curses.A_BOLD if i==0 else 0)
    stdscr.refresh()
    while stdscr.getch() not in (10,13):
        pass

# =========================
# Main Loop (FIXED)
# =========================
def main(stdscr):
    intro(stdscr)

    try: curses.curs_set(0)
    except: pass

    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1,curses.COLOR_WHITE,-1)   # walls
    curses.init_pair(2,curses.COLOR_GREEN,-1)   # player
    curses.init_pair(3,curses.COLOR_RED,-1)     # exit
    curses.init_pair(4,curses.COLOR_MAGENTA,-1) # spikes
    curses.init_pair(5,curses.COLOR_CYAN,-1)    # slow
    curses.init_pair(6,curses.COLOR_YELLOW,-1)  # monsters
    curses.init_pair(8,curses.COLOR_BLACK,-1)   # floor

    stdscr.nodelay(True)
    stdscr.timeout(50)

    level = 1
    width, height = ROOM_WIDTH, ROOM_HEIGHT
    start_time = time.time()

    room, py, px, monsters = generate_room(level,width,height)
    last_monster_move = time.time()

    while True:
        now = time.time()

        # Monster movement timer
        if now - last_monster_move > 0.6:
            for m in monsters:
                m.move(room, py, px)
            last_monster_move = now

        draw_room(stdscr, room, py, px, monsters, level, start_time)

        key = stdscr.getch()
        ny,nx = py,px
        if key==ord('w'): ny-=1
        elif key==ord('s'): ny+=1
        elif key==ord('a'): nx-=1
        elif key==ord('d'): nx+=1
        elif key==ord('q'): break

        if 0<=ny<len(room) and 0<=nx<len(room[0]) and room[ny][nx] != '#':
            py,px = ny,nx
            tile = room[ny][nx]

            if tile == SPIKE:
                level = max(1, level-1)
            elif tile == 'E':
                level += 1
                if width < MAX_ROOM_WIDTH and height < MAX_ROOM_HEIGHT and level % 2 == 0:
                    width += 1; height += 1

            if tile in (SPIKE,'E'):
                room, py, px, monsters = generate_room(level,width,height)
                continue

        # Monster collision
        for m in monsters:
            if (m.y,m.x)==(py,px):
                level = max(1, level-1)
                room, py, px, monsters = generate_room(level,width,height)
                break

curses.wrapper(main)

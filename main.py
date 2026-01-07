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

    def move_towards_player(self, room, py, px, fog_radius, smart=False):
        if smart:
            # Always recalc path
            self.path = astar(room, (self.y, self.x), (py, px))
            if self.path:
                self.y, self.x = self.path.pop(0)
            return

        # Normal movement
        if abs(self.y - py) <= fog_radius and abs(self.x - px) <= fog_radius:
            directions = [(0,1),(0,-1),(1,0),(-1,0)]
            valid = [(dy,dx) for dy,dx in directions if room[self.y+dy][self.x+dx] != '#']
            if valid:
                dy,dx = random.choice(valid)
                self.y += dy
                self.x += dx

# =========================
# Fog & Glowing Effect
# =========================
def is_fog_room(level):
    return level >= 15

def get_fog_radius(level):
    if level < 15: return 999
    if level < 25: return 5
    if level < 35: return 4
    return 3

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
# Room / Maze Generation
# =========================
def carve_path(room, sy, sx, ey, ex):
    y, x = sy, sx
    path = [(y,x)]
    while (y,x) != (ey,ex):
        directions = []
        if x < ex: directions.append((0,1))
        if x > ex: directions.append((0,-1))
        if y < ey: directions.append((1,0))
        if y > ey: directions.append((-1,0))
        dy, dx = random.choice(directions)
        y += dy
        x += dx
        room[y][x] = '.'
        path.append((y,x))
    room[ey][ex] = 'E'
    return path

def add_hazards(room, level, path_cells):
    height = len(room)
    width = len(room[0])
    candidates = [(y,x) for y in range(1,height-1) for x in range(1,width-1)
                  if room[y][x]=='.' and (y,x) not in path_cells]
    if level>=5 and level%5==0:
        spikes = max(1,len(candidates)//12)
        slows = max(1,len(candidates)//14)
        for _ in range(min(spikes,len(candidates))):
            y,x = random.choice(candidates)
            room[y][x] = SPIKE
            candidates.remove((y,x))
        for _ in range(min(slows,len(candidates))):
            y,x = random.choice(candidates)
            room[y][x] = SLOW
            candidates.remove((y,x))

def generate_room(level, width, height):
    # ===== LEVEL 50 FINAL =====
    if level == 50:
        width, height = 25,15
        room = [['.' for _ in range(width)] for _ in range(height)]
        for y in range(height):
            for x in range(width):
                if y==0 or y==height-1 or x==0 or x==width-1:
                    room[y][x] = '#'

        for _ in range(50):
            y,x = random.randint(1,height-2), random.randint(1,width-2)
            room[y][x] = '#'

        py, px = 1,1
        ey, ex = height-2, width-2
        room[ey][ex] = ' '  # exit not visible yet
        path_cells = carve_path(room, py, px, ey, ex)
        add_hazards(room, level, path_cells)

        monsters = [Monster(height//2, width//2)]
        return room, "FINAL MAZE", py, px, monsters, (ey,ex)

    # ===== NORMAL ROOMS =====
    room = [['.' for _ in range(width)] for _ in range(height)]
    for y in range(height):
        for x in range(width):
            if y==0 or y==height-1 or x==0 or x==width-1:
                room[y][x] = '#'

    py, px = random.randint(1,height-2), random.randint(1,width-2)
    ey, ex = random.randint(1,height-2), random.randint(1,width-2)
    while (ey,ex)==(py,px):
        ey, ex = random.randint(1,height-2), random.randint(1,width-2)
    room[ey][ex] = 'E'

    path_cells = carve_path(room, py, px, ey, ex)
    add_hazards(room, level, path_cells)

    monsters = []
    if level>=25 and is_fog_room(level):
        for _ in range(max(1,(width*height)//50)):
            while True:
                y,x = random.randint(1,height-2), random.randint(1,width-2)
                if room[y][x] == '.':
                    monsters.append(Monster(y,x))
                    break
    return room, "normal", py, px, monsters, None

# =========================
# Draw Room + Fog + Glow
# =========================
def draw_room(stdscr, room, py, px, level, room_type, fog_radius, monsters, start_time, glow_timer=None):
    stdscr.clear()
    elapsed = int(time.time()-start_time)
    minutes, seconds = divmod(elapsed,60)
    stdscr.addstr(0,0,f"Level {level} ({room_type}) | Time {minutes:02}:{seconds:02} | Q quit", curses.A_BOLD)

    bar_width = 20
    filled = int(bar_width*level/MAX_LEVEL)
    bar = "[" + "#"*filled + "-"*(bar_width-filled) + "]"
    stdscr.addstr(0,60,f"{bar} {level}/{MAX_LEVEL}")

    for y,row in enumerate(room):
        for x,ch in enumerate(row):
            draw_y = y+1
            dist = max(abs(y-py), abs(x-px))
            # Fog
            if is_fog_room(level):
                if dist > fog_radius:
                    stdscr.addch(draw_y,x,' ')
                    continue
                # Glow effect
                if glow_timer and fog_radius < dist <= fog_radius+1 and time.time()-glow_timer<0.5:
                    stdscr.addch(draw_y,x,ch,curses.A_BOLD|curses.color_pair(7))
                    continue
            # Normal draw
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
                stdscr.addch(draw_y,x,'.',curses.color_pair(1))

    # Monsters
    for m in monsters:
        if not is_fog_room(level) or max(abs(m.y-py),abs(m.x-px))<=fog_radius:
            stdscr.addch(m.y+1,m.x,'M',curses.color_pair(6)|curses.A_BOLD)

    stdscr.refresh()

# =========================
# Intro
# =========================
def intro_screen(stdscr):
    stdscr.clear()
    h,w = stdscr.getmaxyx()
    lines = [
        "DUNGEON ESCAPE",
        "",
        "Goal: Reach the exit 'E' in each room.",
        "",
        "Controls: W/A/S/D to move, Q to quit",
        "",
        "Level 50: Boss Monster Challenge!",
        "",
        "Press ENTER to start..."
    ]
    start_y = (h-len(lines))//2
    for i,line in enumerate(lines):
        stdscr.addstr(start_y+i,(w-len(line))//2,line,curses.A_BOLD if i==0 else 0)
    stdscr.refresh()
    while True:
        key = stdscr.getch()
        if key in (10,13): break

# =========================
# Level 50 Flashing Intro
# =========================
def level50_intro(stdscr):
    h,w = stdscr.getmaxyx()
    msg = "FINAL CHALLENGE! SURVIVE!"
    for _ in range(6):
        stdscr.clear()
        stdscr.refresh()
        time.sleep(0.3)
        stdscr.addstr(h//2,(w-len(msg))//2,msg,curses.A_BLINK|curses.A_BOLD)
        stdscr.refresh()
        time.sleep(0.3)

# =========================
# Main Loop
# =========================
def main(stdscr):
    intro_screen(stdscr)
    curses.curs_set(0)
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1,curses.COLOR_WHITE,-1)   # walls
    curses.init_pair(2,curses.COLOR_GREEN,-1)   # player
    curses.init_pair(3,curses.COLOR_RED,-1)     # exit
    curses.init_pair(4,curses.COLOR_MAGENTA,-1) # spikes
    curses.init_pair(5,curses.COLOR_CYAN,-1)    # slow
    curses.init_pair(6,curses.COLOR_YELLOW,-1)  # monsters
    curses.init_pair(7,curses.COLOR_BLUE,-1)    # glow

    stdscr.nodelay(True)
    stdscr.timeout(50)

    level = 50
    width,height = 6,6
    start_time = time.time()
    last_monster_move = time.time()
    glow_timer = None

    room, room_type, py, px, monsters, exit_pos = generate_room(level,width,height)
    fog_radius = get_fog_radius(level)
    level50_start = None

    while True:
        now = time.time()

        # Monster movement
        if now - last_monster_move > 0.6:
            smart = (level==50)
            for m in monsters:
                m.move_towards_player(room, py, px, fog_radius, smart=smart)
            last_monster_move = now
            glow_timer = now  # trigger glow effect

        # Spawn exit after 30s in level 50
        if level==50 and level50_start is None:
            level50_start = now
            level50_intro(stdscr)
        if level==50 and now - level50_start >= 30:
            ey,ex = exit_pos
            room[ey][ex] = 'E'

        draw_room(stdscr, room, py, px, level, room_type, fog_radius, monsters, start_time, glow_timer)

        key = stdscr.getch()
        ny,nx = py,px
        if key == ord('w'): ny-=1
        elif key == ord('s'): ny+=1
        elif key == ord('a'): nx-=1
        elif key == ord('d'): nx+=1
        elif key == ord('q'): break

        if 0<=ny<len(room) and 0<=nx<len(room[0]) and room[ny][nx]!='#':
            py,px = ny,nx
            tile = room[ny][nx]

            if tile==SPIKE:
                level=max(1,level-1)
                room,room_type,py,px,monsters,exit_pos = generate_room(level,width,height)
                fog_radius = get_fog_radius(level)
                continue

            if tile==SLOW: time.sleep(0.3)

            if tile=='E':
                if level==50:
                    stdscr.clear()
                    stdscr.addstr(10,10,"YOU BEAT THE FINAL BOSS! VICTORY!",curses.A_BOLD)
                    stdscr.refresh()
                    time.sleep(3)
                    break
                level+=1
                if width<MAX_ROOM_WIDTH and height<MAX_ROOM_HEIGHT and level%2==0:
                    width+=1; height+=1
                room,room_type,py,px,monsters,exit_pos = generate_room(level,width,height)
                fog_radius = get_fog_radius(level)
                continue

        # Monster collision
        for m in monsters:
            if (m.y,m.x)==(py,px):
                level=max(1,level-1)
                room,room_type,py,px,monsters,exit_pos = generate_room(level,width,height)
                fog_radius = get_fog_radius(level)
                break

curses.wrapper(main)

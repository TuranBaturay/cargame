import random
import pygame
import batFramework as bf
import math
import os
from mystyle import MyStyle
bf.init(
    resolution=(480,320),
    flags = pygame.SCALED,
    window_caption="Car Game",
    resource_path="data",
    default_font_size=8,
    default_font="fonts/batFont.ttf",
    fps_limit=60
)


class SliderWidthStyle(bf.gui.Style):
    def apply(self, w):
        if isinstance(w,bf.gui.Slider):
            w.set_spacing(bf.spacing.MAX)
            w.meter.add_constraints(bf.gui.PercentageWidth(.5))
            w.meter.handle.add_constraints(bf.gui.MinHeight(12),bf.gui.AspectRatio(reference_axis=bf.axis.VERTICAL))

cache = {}

def draw_rotated(original:pygame.Surface,dest_surface:pygame.Surface, source_surface:pygame.Surface, source_rect:pygame.FRect, angle:float, relative_pivot:tuple[float],flags:int=0):
    global cache
    # Get the pivot point on the original surface (relative to source_rect)
    pivot = pygame.Vector2(relative_pivot)

    # Calculate the offset from the pivot to the topleft corner of the surface
    offset = pygame.Vector2(source_surface.get_size()) / 2 - pivot

    # Rotate the source surface around its center
    used_angle = int(angle/2) * 2
    if (original,used_angle) in cache:
        rotated_surface = cache[(original,used_angle)]
    else:
        rotated_surface = pygame.transform.rotate(source_surface, angle)
        cache[(original,used_angle)] = rotated_surface
    rotated_rect = rotated_surface.get_rect(center=(source_rect.topleft + pivot - offset).elementwise() + offset.rotate(-angle))

    dest_surface.blit(rotated_surface, rotated_rect.topleft,special_flags=flags)

def smooth_bump(x, radius, center=0,amplitude=1):
    """
    Normalized smooth bump that peaks at x = c and fades out over distance ±r.
    - x: current distance
    - radius: total fade range
    - center: center of bump (peak point)
    - amplitude: amplitude of the bump at the peak
    """
    z = (x - center) / radius
    if abs(z) >= 1:
        return 0
    return amplitude * math.exp(1)*math.exp(-1 / (1 - z * z))

class Car(bf.Sprite, bf.DynamicEntity):

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.angle = 0
        self.speed = 0
        self.direction = pygame.Vector2(1,0).rotate(self.angle)

    def set_angle(self,angle):
        self.angle = angle % 360
        self.direction = pygame.Vector2(1,0).rotate(self.angle)

    def draw(self, camera):

        

        draw_rotated(
            self.original_surface,
            camera.surface, self.surface,
            camera.world_to_screen(self.rect.move(-2,2)),
            -self.angle,
            self.surface.get_rect().center,
            pygame.BLEND_SUB
        )
        draw_rotated(
            self.original_surface,
            camera.surface, self.surface,
            camera.world_to_screen(self.rect),
            -self.angle,
            self.surface.get_rect().center
        )

class CarController(bf.DynamicEntity):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.control = bf.ActionContainer()
        self.direction = pygame.Vector2(1,0)
        self.top_speed = 100          # px/sec
        self.top_reverse_speed = 50
        self.acceleration = 70       # px/sec²
        self.friction = 40            # speed lost per second
        self.steering_speed = 300     # deg/sec
        self.angle = 0.0              # car’s heading
        self.steering_input = 0       # -1=left, 0=center, +1=right

    def do_reset_actions(self):
        self.control.reset()

    def do_process_actions(self, event):
        self.control.process_event(event)

    def check_collision_y(self):
        pass

    def check_collision_x(self):
        pass

    def update(self, dt):
        super().update(dt)

        # Steering input (–1…+1)
        steer = 0
        if self.control["left"]:
            steer -= 1
        if self.control["right"]:
            steer += 1

        # Maintain a single scalar speed along the facing direction
        #    positive = forward, negative = reverse
        speed = self.velocity.dot(self.direction)

        # Acceleration/braking
        if self.control["up"]:
            print("up")
            speed += self.acceleration * dt
        elif self.control["down"]:
            # if moving forward, brake first
            if speed > 0:
                speed -= self.acceleration * dt * 2
            else:
                # already stopped or reversing → go more negative
                speed -= self.acceleration * dt
        else:
            # no input → friction toward zero
            if speed > 0:
                speed -= self.friction * dt
                speed = max(speed, 0)
            elif speed < 0:
                speed += self.friction * dt
                speed = min(speed, 0)

        # Clamp to top speed
        speed = max(-self.top_reverse_speed, min(self.top_speed, speed))

        # Apply steering only when moving
        if abs(speed) > 0.01:
            # forward → steer normally; reverse → flip turn direction
            flip = 1 if speed > 0 else -1
            self.angle += steer * self.steering_speed * dt * flip
            self.angle %= 360

        # Update facing vector & velocity
        self.direction = pygame.Vector2(
            math.cos(math.radians(self.angle)),
            math.sin(math.radians(self.angle))
        )
        self.velocity = self.direction * speed
        # Move & collide
        self.rect.x += self.velocity.x * dt
        self.check_collision_x()
        self.rect.y += self.velocity.y * dt
        self.check_collision_y()

class Auto(Car):
    def __init__(self):
        sprite = random.choice(["car","car2"])
        super().__init__(f"graphics/images/{sprite}.png")
        self.surface.set_colorkey(bf.color.BLACK)
        self.original_surface = pygame.Surface(self.surface.get_size()).convert_alpha()

        self.original_surface.fill((0, 0, 0, 0))
        self.original_surface.blit(self.surface, (0, 0))
        self.dot_alignment = 0

        tint_color = bf.utils.random_color(150,255)
        self.surface = self.original_surface.copy()
        self.surface.fill(tint_color, special_flags=pygame.BLEND_RGBA_MULT)


        self.target_rect = pygame.FRect(0,0,10,10)
        self.hitbox = pygame.FRect(0,0,10,10)
        self.top_speed = 100
        self.acceleration = 400
        self.rotation_speed = 180  # degrees per second
        self.route = []
        self.prediction_timer = 0  # Add timer for path updates
        self.prediction_color = bf.utils.random_color(130,240)

    def set_top_speed(self,value):
        self.top_speed = self.top_speed = value
        return self
    
    def set_rotation_speed(self,value):
        self.rotation_speed = value
        return self
    
    def set_acceleration(self,value):
        self.acceleration = value
        return self

    def __str__(self):
        return f"Car({self.uid})"

    def do_when_added(self):
        self.track: bf.gui.Widget = bf.ResourceManager().get_sharedVar("track")
        self.index = None
        if len(self.track.children)>1:
            self.index = 0
            self.target_rect.center = self.track.children[self.index].rect.center
            self.set_angle(pygame.Vector2(self.rect.center).angle_to(self.target_rect.center))
        else:
            self.kill()

    def next_point(self):
        self.index = (self.index + 1) % len(self.track.children)

    def calculate_movement(self, state: dict, dt: float, track_nodes: list[bf.gui.Widget]) -> dict:
        """
        Calculate new state based on current state and track nodes.
        Returns updated state dictionary.
        """
        pos = state['pos']
        angle = state['angle']
        direction = state['direction']
        speed = state['speed']
        index = state['index']

        # Get current and next track nodes

        #t is the current target
        t : bf.gui.Widget       = track_nodes[index  % len(track_nodes)]
        #t next is the target after t
        t_next : bf.gui.Widget  = track_nodes[(index + 1) % len(track_nodes)]
        # always t != t_next (at least 2 nodes in track all the time)

        v_t = pygame.Vector2(t.rect.center)
        v_t_next = pygame.Vector2(t_next.rect.center)

        if (v_t_next - v_t).length() == 0:
            self.kill()
            return {
                'pos': pos,
                'angle': angle,
                'direction': direction,
                'speed': speed,
                'index': index,
                'velocity': self.velocity
            }
    
        route_direction = (v_t_next - v_t).normalize()
        dot = route_direction.dot(direction)

        # Calculate target position
        if dot > 0:
            target_center = v_t
        else:
            r = bf.ResourceManager().get_sharedVar("bump_range").value
            max_shift = bf.ResourceManager().get_sharedVar("bump_shift").value
            c = bf.ResourceManager().get_sharedVar("bump_center").value
            to_target = v_t - pos
            shift_amount = smooth_bump(to_target.length(), r, c,amplitude=max_shift)
            target_center = v_t - route_direction * shift_amount


        # Movement calculations
        to_target = target_center - pos
        distance = to_target.length()

        # Steering
        if distance > 1e-2:
            target_angle = -to_target.angle_to(pygame.Vector2(1, 0))
            diff = (target_angle - angle + 180) % 360 - 180
            turn_amount = max(-self.rotation_speed * dt, min(self.rotation_speed * dt, diff))
            angle = (angle + turn_amount) % 360
            direction = pygame.Vector2(1, 0).rotate(angle)

        # Speed adjustments
        alignment = 0.5 * (direction.dot((v_t_next-pos).normalize())+1) if distance > 1e-2 else 1
        self.dot_alignment = alignment

        if alignment > 0 and distance > 10 :
            speed += self.acceleration * alignment * dt
        else:
            speed -=  speed * (1-alignment)
        speed = max(5, min(self.top_speed, speed))

        # Update position
        velocity = direction * speed
        pos += velocity * dt

        # Check if reached target
        hitbox = pygame.FRect(0, 0, self.hitbox.width, self.hitbox.height)
        hitbox.center = pos
        if pygame.FRect(target_center[0]-5, target_center[1]-5, 10, 10).colliderect(hitbox):
            index = (index + 1) % len(track_nodes)

        return {
            'pos': pos,
            'angle': angle,
            'direction': direction,
            'speed': speed,
            'index': index,
            'velocity': velocity
        }

    def simulate_path(self, steps: int, dt: float, interpolation_steps: int = 3) -> list:
        """
        Simulate path with interpolated points between predictions.
        Args:
            steps: Number of prediction steps
            dt: Time step for prediction
            interpolation_steps: Number of points to interpolate between predictions
        """
        state = {
            'pos': pygame.Vector2(self.rect.center),
            'angle': self.angle,
            'direction': pygame.Vector2(1, 0).rotate(self.angle),
            'speed': self.speed,
            'index': self.index
        }
        path = []
        prev_pos = state['pos']

        # Use fixed time steps for prediction
        for _ in range(steps):
            state = self.calculate_movement(state, dt, self.track.children)
            current_pos = pygame.Vector2(state['pos'])
            
            # Interpolate between previous and current position
            for i in range(interpolation_steps):
                t = i / interpolation_steps
                interpolated_pos = prev_pos.lerp(current_pos, t)
                path.append(interpolated_pos.xy)
                
            prev_pos = current_pos

        return path

    def do_update(self, dt):

        if self.index is None:
            return

        if bf.ResourceManager().get_sharedVar("paused").value:
            return

        ui_state = bf.ResourceManager().get_sharedVar("ui").value
        dt *= bf.ResourceManager().get_sharedVar("simulation_speed").value

        if ui_state > 0:
            prediction_refresh_rate = bf.ResourceManager().get_sharedVar("prediction_refresh_rate").value
            
            # Update prediction path less frequently
            self.prediction_timer += dt
            if self.prediction_timer >= prediction_refresh_rate:
                self.prediction_timer = 0
                # Reduce prediction steps since we're adding interpolated points
                actual_steps = bf.ResourceManager().get_sharedVar("prediction_step").value // 2
                prediction_dt = bf.ResourceManager().get_sharedVar("prediction_interval").value
                self.route = self.simulate_path(actual_steps, prediction_dt, 3)
            
        # Update real movement using the same logic
        state = self.calculate_movement({
            'pos': pygame.Vector2(self.rect.center),
            'angle': self.angle,
            'direction': self.direction,
            'speed': self.speed,
            'index': self.index
        }, dt, self.track.children)

        # Apply new state
        self.rect.center = state['pos']
        self.angle = state['angle']
        self.direction = state['direction']
        self.speed = state['speed']
        self.index = state['index']
        self.velocity = state['velocity']
        self.hitbox.center = self.rect.center

    def draw(self, camera:bf.Camera):
        ui_state = bf.ResourceManager().get_sharedVar("ui").value
        # color = bf.color.mult(bf.color.CLOUD,0.8)
        color = self.prediction_color
        if self.route:
            if ui_state==0:
                pass
            elif ui_state == 1: 
                for p in self.route[1::10]:
                    pygame.draw.aacircle(camera.surface,color,camera.world_to_screen_point(p),3,0)
            elif ui_state == 2:
                pygame.draw.aalines(camera.surface,color,False,[camera.world_to_screen_point(p) for p in self.route])

        super().draw(camera)

class Player(Car,CarController):
    def __init__(self):
        super().__init__("graphics/images/car.png",(16,16))
        self.surface.set_colorkey(bf.color.BLACK)

    def do_when_added(self):
        self.control.add_actions(*bf.DirectionalKeyControls())

    def check_collision_y(self):
        if self.rect.bottom >= bf.const.HEIGHT:
            self.velocity.y = 0
            self.rect.bottom = bf.const.HEIGHT
        elif self.rect.top <= 0:
            self.velocity.y = 0
            self.rect.top = 0        

    def check_collision_x(self):
        if self.rect.right >= bf.const.WIDTH:
            self.velocity.x = 0
            self.rect.right = bf.const.WIDTH
        elif self.rect.left <= 0: 
            self.velocity.x = 0
            self.rect.left = 0

class Anchor(bf.gui.Shape,bf.gui.DraggableWidget):
    def do_when_added(self):
        self.set_color(bf.color.ORANGE_SHADE)
        self.set_outline_color(bf.color.ORANGE)
        bf.ResourceManager().get_sharedVar("road").mark_dirty()

    def do_when_removed(self):
        bf.ResourceManager().get_sharedVar("road").mark_dirty()
        super().do_when_removed()

    def do_on_click_down(self, button,event=None):
        if button == 3:
            self.kill()
            track = bf.ResourceManager().get_sharedVar("track")
            track.color_first()

    def do_on_drag(self, drag_start, drag_end):
        old_pos = self.rect.topleft
        super().do_on_drag(drag_start, drag_end)
        new_pos = self.rect.topleft
        if old_pos != new_pos:
            bf.ResourceManager().get_sharedVar("road").mark_dirty()
    
    def draw(self, camera):
        super().draw(camera)
        if self.is_hovered:
            track = bf.ResourceManager().get_sharedVar("track")
            if len(track.children) < 2 : return
            i = track.children.index(self)
            prev_child = track.children[i - 1]
            next_child = track.children[(i + 1) % len(track.children)]

            prev_vector = pygame.Vector2(prev_child.rect.center)
            next_vector = pygame.Vector2(next_child.rect.center)
            current_vector = pygame.Vector2(self.rect.center)

            to_prev = (prev_vector - current_vector)
            to_next = (next_vector - current_vector)
            dist_next = to_next.length()
            dist_prev = to_prev.length()
            if to_prev.length() == 0 or to_next.length() == 0:
                return
            to_prev.normalize_ip()
            to_next.normalize_ip()

            if (to_prev.cross(to_next) > 0):
                bf.utils.draw_arc_by_points(
                    camera.surface,bf.color.CLOUD,
                    camera.world_to_screen_point(current_vector+to_prev*min(30,dist_prev//2)),
                    camera.world_to_screen_point(current_vector+to_next*min(30,dist_next//2)),
                    width=2,antialias=True
                )
            else:
                bf.utils.draw_arc_by_points(
                    camera.surface,bf.color.CLOUD,
                    camera.world_to_screen_point(current_vector+to_next*min(30,dist_next//2)),
                    camera.world_to_screen_point(current_vector+to_prev*min(30,dist_prev//2)),
                    width=2,antialias=True
                )

class Track(bf.gui.InteractiveWidget):
    def __init__(self):
        super().__init__()
        self.rect.size = bf.const.RESOLUTION
        self.drawn_by_group = True
        self.children : list[Anchor]= []
        self.set_click_pass_through(True)

    def __str__(self):
        return "Track"

    def load_from(self,data:list[tuple[float,float]]):
        self.children.clear()
        self.add(*[Anchor().set_center(*p).set_visible(self.visible) for p in data])
        
        # for i in range(len(data)):
        #     self.children[i].set_tooltip_text(str(i))

        self.color_first()
        bf.ResourceManager().get_sharedVar("road").mark_dirty()

    def color_first(self):
        if len(self.children) :
            self.children[0].set_color(bf.color.BLUE_SHADE).set_outline_color(bf.color.BLUE)

    def save_to(self)->list[tuple[float,float]]:
        return [a.rect.center for a in self.children]

    def do_on_click_down(self, button,event):
        if not self.is_hovered : return
        if button==1:
            self.add(Anchor().set_center(*self.parent_layer.camera.get_mouse_pos()))
            self.get_root().focus_on(None)
            self.color_first()
    
    def draw(self, camera):
        if self.visible and  len(self.children)>=2:
            pygame.draw.lines(camera.surface,bf.color.mult(bf.color.RED_SHADE,0.8),True,[camera.world_to_screen_point(p.rect.center) for p in self.children],3)
            pygame.draw.lines(camera.surface,bf.color.RED_SHADE,True,[camera.world_to_screen_point(p.rect.center) for p in self.children],1)
        super().draw(camera)

class Road(bf.Drawable):
    def __init__(self):
        super().__init__(bf.const.RESOLUTION,pygame.SRCALPHA)
        self.dirty = True  # Flag to indicate if the road needs to be redrawn

    def mark_dirty(self):
        """Mark the road as needing a redraw."""
        self.dirty = True

    def update_surface(self, camera):
        """Redraw the road surface if necessary."""
        if not self.dirty:
            return
        track = bf.ResourceManager().get_sharedVar("track")

        self.surface.fill((0,0,0,0))  # Transparent background
        if len(track.children) > 1:
            centers = []
            v = pygame.Vector2()
            target = pygame.Vector2()
            radius = bf.ResourceManager().get_sharedVar("dirt").value
            big_radius = bf.ResourceManager().get_sharedVar("grass").value
            interval = bf.ResourceManager().get_sharedVar("road_interval").value
            shadow = bf.ResourceManager().get_sharedVar("road_shadow").value
            for i, c in enumerate(track.children):
                # v.update(camera.world_to_screen_point(c.rect.center))
                v.update(c.rect.center)
                if i == len(track.children) - 1:
                    # target = camera.world_to_screen_point(track.children[0].rect.center)
                    target = track.children[0].rect.center
                else:
                    target = track.children[i+1].rect.center

                    # target = camera.world_to_screen_point(track.children[i + 1].rect.center)
                mvmt = target - v
                distance = mvmt.length()
                mvmt.normalize_ip()
                for _ in range(int(distance // interval)):
                    random.seed(f"{int(v.x)}_{int(v.y)}")
                    r = 0.5 * (random.random() + 0.5)
                    centers.append(((int(v.x), int(v.y)), r))
                    v += mvmt * interval

            # Draw the road on the surface
            for point in centers:
                pygame.draw.aacircle(self.surface, bf.color.mult(pygame.Color(58, 117, 30),0.5), (point[0][0]-shadow,point[0][1]+shadow), point[1] *big_radius)
            for point in centers:
                pygame.draw.aacircle(self.surface, (58, 117, 30), point[0], point[1] *big_radius)
            for point in centers:
                pygame.draw.aacircle(self.surface, (99, 68, 45), point[0], point[1] * radius)

        self.dirty = False  # Reset the dirty flag

    def do_update(self,dt):
        if self.dirty :
            self.update_surface(self.parent_layer.camera)

    # def draw(self, camera):
    #     """Draw the road using the pre-rendered surface."""
    #     self.update_surface(camera)  # Update the surface if necessary
    #     if self.surface:
    #         camera.surface.blit(self.surface, camera.world_to_screen(self.rect))  # Blit the pre-rendered surface

class DraggableContainer(bf.gui.ScrollingContainer, bf.gui.DraggableWidget):

    def do_update(self, dt):
        if not self.rect.collidepoint(self.parent_layer.camera.get_mouse_pos()):
            bf.PropertyEaser(0.05,end_callback=self.hide).add_custom(self.get_alpha,lambda v: self.visit(lambda c,v=v: c.set_alpha(v)),0).start()
            any_focus = []
            self.visit(lambda w,l: l.append(w) if isinstance(w,bf.gui.InteractiveWidget) and w.is_focused else None,True,any_focus)
            if any_focus:
                self.get_root().focus_on(None)

        else:
            bf.PropertyEaser(0.05).add_custom(self.get_alpha,lambda v: self.visit(lambda c,v=v: c.set_alpha(v)),255).start()
            self.show()

class PlayerHandle(bf.gui.Shape,bf.gui.DraggableWidget):
    def __init__(self):
        super().__init__(size=(32,32))
        self.set_alpha(0)
        self.set_click_mask(0,0,1)
        self.set_click_pass_through(False)

    def do_on_drag(self, drag_start_pos, drag_end_pos):
        super().do_on_drag(drag_start_pos, drag_end_pos)
        if self.is_dragged:
            bf.ResourceManager().get_sharedVar("player").set_center(*self.rect.center)

    def do_update(self, dt):
        super().do_update(dt)
        if not self.is_dragged:
            center = bf.ResourceManager().get_sharedVar("player").rect.center
            self.rect.center = center

class MainScene(bf.Scene):
    def do_when_added(self):
        self.set_clear_color(bf.color.WHITE)
        debugger = bf.gui.BasicDebugger().add_constraints(bf.gui.AnchorTopRight())
        debugger.add_dynamic("cars", lambda: len(list(self.get_by_tags("auto"))))
        self.root.add(debugger)

        self.add_actions(
            bf.Action("space").add_key_control(pygame.K_SPACE),
            bf.Action("mass").add_key_control(pygame.K_s)
        )
        #Setup layers
        self.get_layer("world").camera.set_max_zoom(4)

        self.world_root = bf.gui.Root(self.get_layer("world").camera).set_render_order(float("inf"))

        # Initialize track and road
        self.player = Player()
        self.track = Track().add_constraints(bf.gui.FillX(), bf.gui.FillY())
        self.road = Road()

        bf.ResourceManager().set_sharedVar("track", self.track)
        bf.ResourceManager().set_sharedVar("road", self.road)
        bf.ResourceManager().set_sharedVar("player", self.player)


        # Add entities to the world layer and set render order
        self.add("world", self.road,self.world_root)
        # self.add("world",self.player)

        self.road.set_render_order(-99)
        self.player.set_render_order(math.inf)
        self.world_root.add(self.track)
        self.world_root.add(PlayerHandle())

        cam_control = bf.templates.CameraController()
        cam_control.mouse_actions["drag"].replace_mouse_control(mouse=1,new_mouse=2)
        self.add("world",cam_control)

        # Set shared variables
        dirt_var = bf.gui.SyncedVar(20).set_modify_callback(lambda _ : self.road.mark_dirty())
        grass_var = bf.gui.SyncedVar(30).set_modify_callback(lambda _ : self.road.mark_dirty())
        road_interval = bf.gui.SyncedVar(4).set_modify_callback(lambda _ : self.road.mark_dirty())
        road_shadow = bf.gui.SyncedVar(4).set_modify_callback(lambda _ : self.road.mark_dirty())

        bf.ResourceManager().set_sharedVars({
            "ui":bf.gui.SyncedVar(0),
            "bump_range": bf.gui.SyncedVar(28),
            "bump_shift": bf.gui.SyncedVar(30),
            "bump_center": bf.gui.SyncedVar(54),
            "prediction_step": bf.gui.SyncedVar(30),
            "prediction_interval": bf.gui.SyncedVar(0.1),
            "prediction_refresh_rate": bf.gui.SyncedVar(0.1),
            "simulation_speed": bf.gui.SyncedVar(1),
            "paused": bf.gui.SyncedVar(False),
            "dirt": dirt_var,
            "grass": grass_var,
            "road_interval": road_interval,
            "road_shadow": road_shadow,
            "follow_player": bf.gui.SyncedVar(False)
        })

        self.init_gui()

        

    def init_gui(self):

        ti = bf.gui.TextInput().set_tooltip_text("Set the filename for load/save")
        self.file_name_input = ti
        file_name_input = (
            bf.gui.TextInput()
            .set_tooltip_text("Set the filename for load/save")
        )
        
        frame = DraggableContainer(bf.gui.Column(2).set_child_constraints(bf.gui.FillX()))
        frame.set_padding((8,20,8,8))
        frame.add_constraints(
            bf.gui.PercentageWidth(0.35),
            bf.gui.PercentageHeight(0.3)
        )
        frame.add(
            bf.gui.Container(bf.gui.RowFill(2).set_child_constraints(bf.gui.CenterY()))
            .add_constraints(bf.gui.FillX())
            .add(
                bf.gui.Slider("UI Opacity", 1) 
                .set_range(0.1, 1)
                .set_step(0.1)
                .set_value(1)
                .set_modify_callback(lambda v: self.get_layer("hud").camera.surface.set_alpha(int(v * 255)))
                .set_tooltip_text("Adjust the opacity of the UI")
                .add_tags("ui_slider"),

                bf.gui.Selector(["30 FPS","60 FPS","Unlimited"],1).set_allow_cycle(True)
                .set_modify_callback(lambda s,i: bf.const.set_fps_limit(int(s.split()[0]) if s.split()[0].isnumeric() else 0))
                .set_tooltip_text("Set FPS limit"),
                
            ).set_padding(0).set_outline_width(0),

            bf.gui.Container(bf.gui.RowFill(2),
                bf.gui.Toggle("Show nodes", lambda v: self.track.show() if v else self.track.hide(), True)
                .set_tooltip_text("Toggle visibility of the track nodes"),

                bf.gui.Toggle("Fullscreen", lambda v: pygame.display.toggle_fullscreen())
                .set_tooltip_text("Toggle fullscreen mode"),
            ).set_padding(0).set_outline_width(0),

            ti,

            bf.gui.Container(bf.gui.RowFill(2),
            bf.gui.Button("Load", lambda: self.load_track(ti.get_text()))
            .set_tooltip_text("Load track from file"),

            bf.gui.Button("Save", lambda: self.save_track(ti.get_text()))
            .set_tooltip_text("Save track to file"),

            bf.gui.Button("Clear", lambda: self.remove("world", *self.get_by_tags("auto")))
            .set_tooltip_text("Remove all autos from the world"),
            ).set_padding(0).set_outline_width(0),

            bf.gui.Container(bf.gui.RowFill(2).set_child_constraints(bf.gui.FillY()))
            .set_outline_width(0).set_padding(0)
            .add(
                bf.gui.Label("Visual Cue").set_alignment(bf.alignment.CENTER).add_constraints(bf.gui.CenterY()),
                bf.gui.Selector([0,1,2],0,lambda x : ["None", "Dots", "Lines"][x],bf.ResourceManager().get_sharedVar("ui"))
                .set_allow_cycle(True)
                .set_tooltip_text("Select prediction visualization mode"),

                # bf.gui.Toggle("Follow Player",synced_var=bf.ResourceManager().get_sharedVar("follow_player"))
                # .set_tooltip_text("Toggle camera following the player"),
            ),

            # bf.gui.ScrollingContainer(bf.gui.Column(2).set_child_constraints(bf.gui.FillX())).set_autoresize_h(False).set_size((None,100))
            # .set_padding(0).set_outline_width(0)
            # .add(
                bf.gui.Slider("Prediction Refresh",synced_var=bf.ResourceManager().get_sharedVar("prediction_refresh_rate"))
                .set_range(0.01, 0.2).set_step(0.01).set_snap(True)
                .set_tooltip_text("Adjust the refresh rate for predictions"),

                bf.gui.Slider("Prediction Steps",synced_var=bf.ResourceManager().get_sharedVar("prediction_step"))
                .set_range(10, 100).set_step(1).set_snap(True)
                .set_tooltip_text("Set the number of prediction steps"),

                bf.gui.Slider("Prediction Interval",synced_var=bf.ResourceManager().get_sharedVar("prediction_interval"))
                .set_range(0.001, 0.2).set_step(0.001).set_snap(True)
                .set_tooltip_text("Set the interval between prediction steps"),

                bf.gui.Slider("Turn amplitude",synced_var=bf.ResourceManager().get_sharedVar("bump_shift"))
                .set_range(10,100).set_step(1).set_snap(1)
                .set_tooltip_text("Set the amplitude of the anticipation turn"),

                bf.gui.Slider("Turn range",synced_var=bf.ResourceManager().get_sharedVar("bump_center"))
                .set_range(10,100).set_step(1).set_snap(1)
                .set_tooltip_text("Set the distance of the anticipation turn start"),


                # bf.gui.Slider("Dirt Radius",synced_var=bf.ResourceManager().get_sharedVar("dirt"))
                # .set_range(2, 20).set_step(1)
                # .set_tooltip_text("Adjust the radius of dirt on the road"),

                # bf.gui.Slider("Grass Radius",synced_var=bf.ResourceManager().get_sharedVar("grass"))
                # .set_range(4, 30).set_step(1)
                # .set_tooltip_text("Adjust the radius of grass around the road"),

                # bf.gui.Slider("Road Interval",synced_var=bf.ResourceManager().get_sharedVar("road_interval"))
                # .set_range(2, 20).set_step(1)
                # .set_tooltip_text("Set the interval for road generation"),

                # bf.gui.Slider("Road Shadow",synced_var=bf.ResourceManager().get_sharedVar("road_shadow"))
                # .set_range(2, 20).set_step(1)
                # .set_tooltip_text("Set the distance of the road shadow")
            # )
        )
        self.root.add(frame)


        frame.hide()
        self.n = file_name_input


        pause_container = bf.gui.Container(bf.gui.RowFill()).set_visible(False).add_constraints(bf.gui.FillX())
        
        self.pause_button = bf.gui.Button("||",self.pause_game).set_border_radius((0,4,0,4)).set_tooltip_text("Pause simulation")
        self.resume_button = bf.gui.Button("|>",self.resume_game).set_border_radius((4,0,4,0)).disable().set_tooltip_text("Resume simulation")
        self.pause_button.set_shadow_color(bf.color.CHARCOAL_SHADE)
        self.resume_button.set_shadow_color(bf.color.CHARCOAL_SHADE)


        pause_container.add(self.pause_button,self.resume_button).set_padding(0)

        # topright_container = bf.gui.Container(bf.gui.Column(2))
        topright_container = bf.gui.Container(bf.gui.Column(2))
        topright_container.add_constraints(
            bf.gui.AnchorTopRight(),
            bf.gui.PercentageWidth(0.2))

        topright_container.set_padding(4).set_outline_width(0)#.set_visible(False)
        simulation_slider = (            
            bf.gui.Slider("SPEED",synced_var=bf.ResourceManager().get_sharedVar("simulation_speed")).set_range(0.1,2).set_step(0.1).set_snap(True)
            .add_constraints(bf.gui.FillX()).set_tooltip_text("Set simulation speed")
        )
        simulation_slider.meter.remove_constraints("PercentageWidth").set_autoresize_w(True)
        lb = bf.gui.Label("SIMULATION CONTROL").add_constraints(bf.gui.CenterX()).set_padding(0)
        topright_container.add(
            lb,
            pause_container,
            simulation_slider
        )

        self.root.add(topright_container)
        
    def spawn(self,position=None):
        p = self.get_layer("world").camera.get_mouse_pos()  if position is None else position
        auto = Auto().set_center(*p).add_tags("auto")
        auto.set_top_speed(random.uniform(0.5, 1.2) * auto.top_speed)
        auto.set_rotation_speed(random.uniform(0.9, 1.3) * auto.rotation_speed)
        auto.set_acceleration(random.uniform(0.5, 1.3) * auto.acceleration)
        self.add("world",auto)
        
    def load_track(self, path: str):
        if not path.isalnum() or '\n' in path:
            self.file_name_input.set_text("")
            self.file_name_input.set_outline_color(bf.color.RED)
            return

        self.file_name_input.set_outline_color((96, 125, 139))
        path += ".json"
        data = bf.ResourceManager().load_json_from_file(os.path.join("level", path))

        if data is None:
            self.file_name_input.set_outline_color(bf.color.RED)
            return

        self.track.load_from(data)
        if len(self.track.children) <= 1:
            self.remove("world", *self.get_by_tags("auto"))

    def save_track(self, path: str):
        if not path.isalnum() or '\n' in path:
            self.file_name_input.set_text("")
            self.file_name_input.set_outline_color(bf.color.RED)
            return

        self.file_name_input.set_outline_color((96, 125, 139))
        path += ".json"
        data = self.track.save_to()
        bf.ResourceManager().save_json_to_file(os.path.join("level", path), data)

    def pause_game(self):
        bf.ResourceManager().get_sharedVar("paused").value = True
        self.pause_button.disable()
        self.pause_button.lose_focus()
        self.resume_button.enable()
 
    def resume_game(self):
        bf.ResourceManager().get_sharedVar("paused").value = False
        self.resume_button.disable()
        self.resume_button.lose_focus()
        self.pause_button.enable()

    def do_update(self, dt):
        if bf.ResourceManager().get_sharedVar("follow_player").value:
            # self.get_layer("world_ui").camera.set_center(*self.player.rect.center)
            self.get_layer("world").camera.set_center(*self.player.rect.center)

        if self.actions.is_active("space"):
            self.spawn()
        if self.actions.is_active("mass"):
            for _ in range(50):
                self.spawn(bf.utils.random_point_on_screen(20))
        if  len(self.track.children) < 2 :
            return
        for i, child in enumerate(self.track.children):
            prev_child = self.track.children[i - 1]
            next_child = self.track.children[(i + 1) % len(self.track.children)]

            prev_vector = pygame.Vector2(prev_child.rect.center)
            next_vector = pygame.Vector2(next_child.rect.center)
            current_vector = pygame.Vector2(child.rect.center)

            
            to_prev = (prev_vector - current_vector)
            to_next = (next_vector - current_vector)
            angle = (to_prev.angle_to(to_next))
            angle = abs(angle)
            if angle > 180:
                angle = 360 - angle



if __name__ == "__main__":

    bf.gui.StyleManager().add(MyStyle())
    bf.gui.StyleManager().add(SliderWidthStyle())

    bf.Manager(MainScene("main")).run()

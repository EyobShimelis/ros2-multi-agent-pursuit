#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from turtlesim.srv import Spawn
import random
import math
from turtlesim.srv import Kill
from my_robot_interfaces_multi.msg import AliveTurtles
from my_robot_interfaces_multi.msg import AliveTurtle
from my_robot_interfaces_multi.srv import CatchTurtle
from std_srvs.srv import Empty
from turtlesim.srv import TeleportAbsolute
from turtlesim.srv import SetPen
import time
for i in range(20):
    print(i)
    time.sleep(1)
class TurtleSpawnerNode(Node): 
    def __init__(self):
        super().__init__("turtle_spawner")
        """
        Initializes the Game Manager node.
        Sets up game variables, service clients for interacting with turtlesim,
        and starts the initial pre-game setup timer.
        """
        self.turtle_number=3
        self.score_left = 0
        self.score_right = 0
        self.first_time=True
        self.alive_turtle_list = AliveTurtles()
        self.next_spawn_side = "left"
        self.declare_parameter("spawn_frequency",0.5)
        self.spawn_frequency = self.get_parameter("spawn_frequency").value
        self.client_ = self.create_client(Spawn,"/spawn")
        self.kill_client = self.create_client(Kill, "/kill")
        self.clear_client = self.create_client(Empty, "/clear")
        self.referee_pen_client = self.create_client(SetPen, "/referee/set_pen")
        self.referee_teleport_client = self.create_client(TeleportAbsolute, "/referee/teleport_absolute")
        self.alive_turtle_pub_ = self.create_publisher(AliveTurtles,"alive_turtles", 10)
        self.server_ = self.create_service(CatchTurtle,"/catch_turtle",self.callback_kill_turtle)
        while not self.client_.wait_for_service(timeout_sec=1.0):
            self.get_logger().warn("waiting for add two ints server....")
        self.setup_step = 0
        self.setup_timer = self.create_timer(0.3, self.run_setup)

        
    def run_setup(self):
        """
        A state-machine sequence that prepares the arena.
        It spawns a referee to draw a center dividing line, removes the referee, 
        spawns both competing masters, and starts the main game loop.
        """
        if self.setup_step == 0:
            kill_master = Kill.Request()
            kill_master.name = "turtle1"  
            self.kill_client.call_async(kill_master)

            referee = Spawn.Request()
            referee.x = 5.5
            referee.y = 0.0
            referee.theta = 1.57 
            referee.name = "referee"
            self.client_.call_async(referee)
            self.setup_step += 1

        elif self.setup_step == 1:
            req = SetPen.Request()
            req.r, req.g, req.b = 0, 255, 0 
            req.width = 5
            req.off = 0
            self.referee_pen_client.call_async(req)
            self.setup_step += 1

        elif self.setup_step == 2:
            req = TeleportAbsolute.Request()
            req.x = 5.5
            req.y = 11.0
            req.theta = 1.57
            self.referee_teleport_client.call_async(req)
            self.setup_step += 1
            
        elif self.setup_step == 3:
            kill_ref = Kill.Request()
            kill_ref.name = "referee"
            self.kill_client.call_async(kill_ref)

            master_left = Spawn.Request()
            master_left.x = 2.75
            master_left.y = 5.5
            master_left.theta = 1.57
            master_left.name = "master_left"
            self.client_.call_async(master_left)

            master_right = Spawn.Request()
            master_right.x = 8.25
            master_right.y = 5.5
            master_right.theta = 1.57
            master_right.name = "master_right"
            self.client_.call_async(master_right)
            self.setup_step += 1
            
        elif self.setup_step == 4:
            self.timer = self.create_timer(1.0/self.spawn_frequency, self.spawn_turtle)
            self.setup_timer.cancel()

    def spawn_turtle(self):
        """
        Continuously spawns target turtles at random coordinates.
        Uses an alternating logic (Fairness Patch) to ensure an equal number 
        of targets appear on the left and right sides of the arena.
        """
                
        request = Spawn.Request()
        
        if self.next_spawn_side == "left":
            request.x = random.uniform(0.5, 5.0)  
            self.next_spawn_side = "right"        
        else:
            request.x = random.uniform(6.0, 10.5) 
            self.next_spawn_side = "left"
        request.y = random.uniform(0.5, 10.5)
        request.theta = random.uniform(0.0,2*math.pi)
        request.name = f"turtle{self.turtle_number}"
        self.turtle_number +=1

        new_turtle = AliveTurtle()
        new_turtle.x = request.x
        new_turtle.y = request.y
        new_turtle.name = request.name
        self.alive_turtle_list.turtles.append(new_turtle)

        future = self.client_.call_async(request)
        future.add_done_callback(self.callback_spawner)

        self.alive_turtle_pub_.publish(self.alive_turtle_list)

    def callback_spawner(self, future):
        """Logs the successful spawning of a new target turtle."""
        try:
            response = future.result()
            self.get_logger().info(f'Spawned turtle: {response.name}')
        except Exception as e:
            self.get_logger().error(f'Service call failed: {e}')
    
 
    def callback_kill_turtle(self, request, response):
        """
        Service callback triggered when a master catches a turtle.
        Updates the score, removes the caught turtle from the active list, 
        and triggers the endgame sequence if a master reaches 10 points.
        """
        kill_request = Kill.Request()
        kill_request.name = request.turtle_name  
        self.kill_client.call_async(kill_request)
        
        if request.catcher_name == "master_left":
            self.score_left+=1
            if self.score_left==10:
                self.get_logger().info("MASTER LEFT WINS!")
                self.timer.cancel()
                self.end_game("left")
        else:
            self.score_right+=1
            if self.score_right==10:
                self.get_logger().info("MASTER RIGHT WINS!")
                self.timer.cancel()
                self.end_game("right")
                    
        for i, turtle in enumerate(self.alive_turtle_list.turtles):
            if turtle.name == request.turtle_name:
                del self.alive_turtle_list.turtles[i]
                break 
        
        self.alive_turtle_pub_.publish(self.alive_turtle_list)

        response.success = True
        
        return response
    def end_game(self, winner_side):
        """
        Cleans up the arena upon victory.
        Kills all active masters and targets, clears the background pen lines,
        and initiates the winning celebration sequence.
        """
        for master in ["master_left", "master_right"]:
            req = Kill.Request()
            req.name = master
            self.kill_client.call_async(req)

        for turtle in self.alive_turtle_list.turtles:
            req = Kill.Request()
            req.name = turtle.name
            self.kill_client.call_async(req)

        empty_req = Empty.Request()
        self.clear_client.call_async(empty_req)

        self.celebrate_winner(winner_side)

    def celebrate_winner(self, winner_side):
        """
        Loads the coordinates for the winning master's giant letter ('L' or 'R')
        and starts the timer to animate the drawing sequence.
        """
        coords = []

        if winner_side == "left":
            coords = [(4.5, 8.5), (4.5, 7.0), (4.5, 5.5), (4.5, 4.0), (4.5, 2.5), (4.5, 1.0),
                      (6.0, 1.0), (7.5, 1.0)]
        
        elif winner_side == "right":
            coords = [(4.0, 8.5), (4.0, 7.0), (4.0, 5.5), (4.0, 4.0), (4.0, 2.5), (4.0, 1.0), 
                      (4.75, 8.5), (4.75, 5.5),                                               
                      (5.5, 8.5), (6.5, 8.0), (7.0, 7.0), (6.5, 6.0), (5.5, 5.5),             
                      (5.5, 4.0), (6.5, 2.5), (7.5, 1.0)]                                     
        
        self.win_coords = coords
        self.draw_index = 0
        self.draw_side = winner_side
        
        self.draw_timer = self.create_timer(0.1, self.draw_next_turtle)

    def draw_next_turtle(self):
        """
        Timer callback that animates the victory letter by spawning 
        one turtle at a time from the coordinate list to prevent ROS 2 queue overflow.
        """
        if self.draw_index < len(self.win_coords):
            x, y = self.win_coords[self.draw_index]
            req = Spawn.Request()
            req.x = x
            req.y = y
            req.theta = 1.57 
            req.name = f"win_{self.draw_side}_{self.draw_index}"
            self.client_.call_async(req)
            self.draw_index += 1
        else:
            self.draw_timer.cancel()

 
 
def main(args=None):
    rclpy.init(args=args)
    node = TurtleSpawnerNode()
    rclpy.spin(node)
    rclpy.shutdown()
 
 
if __name__ == "__main__":
    main()
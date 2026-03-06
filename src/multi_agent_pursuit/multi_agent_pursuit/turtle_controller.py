#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
import math
from turtlesim.msg import Pose
from geometry_msgs.msg import Twist
from my_robot_interfaces_multi.msg import AliveTurtles
from my_robot_interfaces_multi.msg import AliveTurtle
from my_robot_interfaces_multi.srv import CatchTurtle
from turtlesim.srv import SetPen
import time
for i in range(20):
    print(i)
    time.sleep(1)
class TurtleControllerNode(Node):
    def __init__(self):
        """
        Initializes an independent master controller node.
        Reads dynamic parameters to establish operational bounding boxes, 
        sets up movement publishers/subscribers, and prepares the pen color.
        """
        super().__init__("turtle_controller")

        self.declare_parameter("turtle_name", "master_left")
        self.declare_parameter("x_min", 0.0)
        self.declare_parameter("x_max", 5.5)
        
        self.turtle_name = self.get_parameter("turtle_name").value
        self.x_min = self.get_parameter("x_min").value
        self.x_max = self.get_parameter("x_max").value

        self.pen_client = self.create_client(SetPen, f"/{self.turtle_name}/set_pen")
        self.pen_setup_timer = self.create_timer(0.5, self.setup_pen)

        self.catch_in_progress = False
        self.turtle_to_catch_: AliveTurtle =None
        self.x_limit=5.5
        self.subscriber_ = self.create_subscription(
            Pose,f"/{self.turtle_name}/pose",self.call_back,10)
        self.publisher_ = self.create_publisher(
            Twist,f"/{self.turtle_name}/cmd_vel",10)
        self.alive_turtles_subsriber_ = self.create_subscription(
            AliveTurtles,"alive_turtles",self.call_back_alive_turtles,10)
        self.client_ = self.create_client(CatchTurtle,"/catch_turtle")
    
    def call_back(self,pose_msg:Pose):
        """
        Pose callback loop that acts as a Proportional (P) Controller.
        Calculates the required linear and angular velocities to intercept 
        the target turtle and triggers the catch service upon proximity.
        """
        self.pose_ = pose_msg
        if self.turtle_to_catch_ == None:
            twist = Twist()
            twist.linear.x = 0.0
            twist.angular.z = 0.0
            self.publisher_.publish(twist)
            return

        self.distance = ((pose_msg.x-self.turtle_to_catch_.x)**2+(pose_msg.y-self.turtle_to_catch_.y)**2)**0.5
        dist_x = self.turtle_to_catch_.x - pose_msg.x
        dist_y = self.turtle_to_catch_.y - pose_msg.y
        self.angle = math.atan2(dist_y, dist_x)
        self.move_angle=self.angle - pose_msg.theta
        if self.move_angle > math.pi:
            self.move_angle -= 2 * math.pi
        elif self.move_angle < -math.pi:
            self.move_angle += 2 * math.pi

        twist = Twist()
        k_linear=2.0
        k_angular=2.0
        min_speed= 0.0
        max_speed = 5.5
        if self.distance < 0.5:
            twist.linear.x = 0.0
            twist.angular.z = 0.0

            if not self.catch_in_progress:
                self.catch_in_progress = True
                
                kill_request = CatchTurtle.Request()
                kill_request.turtle_name = self.turtle_to_catch_.name
                
                kill_request.catcher_name = self.turtle_name

                future = self.client_.call_async(kill_request)
                future.add_done_callback(self.catch_turtle_done)

        else:
            twist.linear.x = max(min(k_linear * self.distance, max_speed), min_speed)
            twist.angular.z = k_angular * self.move_angle
                                        
        self.publisher_.publish(twist)
    
    def setup_pen(self):
        """
        One-shot timer callback that assigns a specific trail color 
        (Red for Left Master, Yellow for Right Master) based on node parameters.
        """
        if self.pen_client.service_is_ready():
            req = SetPen.Request()
            
            if self.turtle_name == "master_left":
                req.r, req.g, req.b = 255, 0, 0 
            else:
                req.r, req.g, req.b = 255, 255, 0 
                
            req.width = 4 
            req.off = 0
            
            self.pen_client.call_async(req)
            self.pen_setup_timer.cancel() 

    def call_back_alive_turtles(self, msg: AliveTurtles):
        """
        Subscribes to the live game state.
        Filters out targets that are outside this master's designated bounding box 
        and calculates the shortest path to lock onto the closest valid target.
        """
        if not hasattr(self, 'pose_'):
            return
            
        if not self.catch_in_progress:
 
            valid_turtles = []
            for turtle in msg.turtles:
                if self.x_min <= turtle.x <= self.x_max:
                    valid_turtles.append(turtle)

            if len(valid_turtles) > 0:
                shortest_distance = ((self.pose_.x - valid_turtles[0].x)**2 + (self.pose_.y - valid_turtles[0].y)**2)**0.5
                self.turtle_to_catch_ = valid_turtles[0]
                
                for turtle in valid_turtles:
                    dist_turtle = ((self.pose_.x - turtle.x)**2 + (self.pose_.y - turtle.y)**2)**0.5
                    if dist_turtle < shortest_distance:
                        self.turtle_to_catch_ = turtle
                        shortest_distance = dist_turtle
            else:
                self.turtle_to_catch_ = None
                    
    def catch_turtle_done(self, future):
        """Resets the catching state once the catch service call is completed."""
        self.catch_in_progress = False
        self.turtle_to_catch_ = None
    
    
 
 
def main(args=None):
    rclpy.init(args=args)
    node = TurtleControllerNode()
    rclpy.spin(node)
    rclpy.shutdown()
 
 
if __name__ == "__main__":
    main()
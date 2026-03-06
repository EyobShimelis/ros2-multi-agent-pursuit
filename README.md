# ROS 2 Multi-Agent Pursuit Arena 🐢🔥

An autonomous multi-agent simulation where two "Master" turtles compete to capture targets in a dynamically managed arena.

<div align="center">
  <video src="https://github.com/user-attachments/assets/9ab60618-0838-4873-a82d-d36e373f1356" width="100%" controls></video>
</div>


## 🚀 Key Features
* **Referee State Machine:** Orchestrates a pre-game ritual where a referee turtle draws a center-line boundary and initializes competitors.
* **Proportional (P) Control:** Master turtles use a P-controller to calculate intercept trajectories based on live Pose subscriptions.
* **Fairness Logic:** A custom "Fairness Patch" ensures target turtles are distributed equally across both sides of the arena to maintain competitive balance.
* **Victory Animation:** Upon reaching 10 points, the winning node triggers an endgame sequence that draws the winner's initial using coordinate-based spawning.

## 🛠 Tech Stack
* **ROS 2**
* **Python 3**
* **Turtlesim API**
* **Custom ROS 2 Interfaces** (Msg/Srv)

## 📁 Project Structure
* `my_robot_interfaces_multi`: Custom definitions for turtle tracking and catch services.
* `multi_agent_pursuit`: Core logic for the Spawner (Game Engine) and Controller (AI).
* `my_robot_bringup_multi`: Launch files to spin up the entire system with one command.

## 💡 Acknowledgments
Inspired by the *ROS 2 for Beginners* course. I extended the base concepts by implementing the multi-agent competition logic, the referee setup sequence, and the automated victory celebration.

from typing import ClassVar, Mapping, Sequence, Any, Dict, Optional, cast

from typing_extensions import Self

from viam.components.base import Base
from viam.components.motor import Motor
from viam.module.types import Reconfigurable
from viam.module.module import Module
from viam.proto.app.robot import ComponentConfig
from viam.proto.common import ResourceName, Vector3
from viam.resource.base import ResourceBase
from viam.resource.registry import Registry, ResourceCreatorRegistration
from viam.resource.types import Model, ModelFamily
from viam.utils import ValueTypes
from viam.logging import getLogger
from djitellopy import Tello, BackgroundFrameRead
import cv2


LOGGER = getLogger(__name__)


class TelloBase(Base, Reconfigurable):
    """
    MyBase implements a base that only supports set_power
    (basic forward/back/turn controls) is_moving (check if in motion), and stop
    (stop all motion).

    It inherits from the built-in resource subtype Base and conforms to the
    ``Reconfigurable`` protocol, which signifies that this component can be
    reconfigured. Additionally, it specifies a constructor function
    ``MyBase.new_base`` which confirms to the
    ``resource.types.ResourceCreator`` type required for all models.
    """

    MODEL: ClassVar[Model] = Model(
        ModelFamily("john", "tello"), "drone")
    my_tello: Tello
    frame_read: BackgroundFrameRead
    isFlying = False


    def __init__(self, name: str):
        super().__init__(name)

    # Constructor
    @classmethod
    def new_base(cls,
                 config: ComponentConfig,
                 dependencies: Mapping[ResourceName, ResourceBase]) -> Self:
        base = cls(config.name)
        print("yo yo new_base")
        base.reconfigure(config, dependencies)
        return base

    # Validates JSON Configuration
    @classmethod
    def validate_config(cls, config: ComponentConfig) -> Sequence[str]:
        return []

    # Handles attribute reconfiguration
    def reconfigure(self,
                    config: ComponentConfig,
                    dependencies: Mapping[ResourceName, ResourceBase]):
        print("yo yo reconfig")

        # self.my_tello = Tello()
        # self.my_tello.connect()
        # self.my_tello.streamon()
        # self.frame_read = self.my_tello.get_frame_read()
        print("yo yo done reconfig")

    """
    Implement the methods the Viam RDK defines for the base API
    (rdk:component:base)
    """

    # move_straight: move straight in cm
    async def move_straight(self,
                            distance: int,
                            velocity: float,
                            *,
                            extra: Optional[Dict[str, Any]] = None,
                            timeout: Optional[float] = None,
                            **kwargs):
        
        if self.isFlying != True:
            self.my_tello.takeoff()
            self.isFlying = True
        self.my_tello.go_xyz_speed(x=int(distance/10), y=0, z=0, speed=int(velocity/10))


    # spin: unimplemented
    async def spin(self,
                   angle: float,
                   velocity: float,
                   *,
                   extra: Optional[Dict[str, Any]] = None,
                   timeout: Optional[float] = None,
                   **kwargs):
        if self.isFlying != True:
            self.my_tello.takeoff()
            self.isFlying = True
        self.my_tello.rotate_counter_clockwise(int(angle))

    # set_power: set the linear and angular velocity of the left and right
    # motors on the base
    async def set_power(self,
                        linear: Vector3,
                        angular: Vector3,
                        *,
                        extra: Optional[Dict[str, Any]] = None,
                        timeout: Optional[float] = None,
                        **kwargs):
        left_right_velocity = int(linear.x*100)
        forward_backward_velocity = int(linear.y*100)
        up_down_velocity = int(linear.z*100)
        yaw_velocity = int(angular.z*100)

        if self.isFlying != True:
            self.my_tello.takeoff()
            self.isFlying = True
        self.my_tello.send_rc_control(left_right_velocity, forward_backward_velocity,up_down_velocity,yaw_velocity)

    # set_velocity: unimplemented
    async def set_velocity(self,
                           linear: Vector3,
                           angular: Vector3,
                           *,
                           extra: Optional[Dict[str, Any]] = None,
                           timeout: Optional[float] = None,
                           **kwargs):
        left_right_velocity = int(linear.x/10)
        forward_backward_velocity = int(linear.y/10)
        up_down_velocity = int(linear.z/10)
        yaw_velocity = int(angular.z)
        if self.isFlying != True:
            self.my_tello.takeoff()
            self.isFlying = True
        self.my_tello.send_rc_control(left_right_velocity, forward_backward_velocity,up_down_velocity,yaw_velocity)

    # get_properties: unimplemented
    async def get_properties(self,
                             extra: Optional[Dict[str, Any]] = None,
                             timeout: Optional[float] = None,
                             **kwargs):
        raise NotImplementedError

    # stop: stop the base from moving by stopping both motors
    async def stop(self,
                   *,
                   extra: Optional[Dict[str, Any]] = None,
                   timeout: Optional[float] = None,
                   **kwargs):
        # save_as = "stopping.png"
        # cv2.imwrite(save_as, self.frame_read.frame)
        # if self.isFlying:
        #     self.my_tello.land()
        #     self.isFlying = False
        # raise NotImplementedError
        if self.isFlying:
            self.my_tello.send_rc_control(0, 0, 0, 0)
        print("someone tried to stop")


    # is_moving: check if either motor on the base is moving with motors'
    # is_powered
    async def is_moving(self,
                        *,
                        extra: Optional[Dict[str, Any]] = None,
                        timeout: Optional[float] = None,
                        **kwargs) -> bool:
        return self.isFlying
    
    # async def do_command(self, command: Mapping[str, bool | SupportsBytes | SupportsFloat | List | Mapping | str | None], *, timeout: float | None = None, **kwargs) -> Mapping[str, bool | SupportsBytes | SupportsFloat | List | Mapping | str | None]:
    async def do_command(self, command: Mapping[str, bool| None], *, timeout: float | None = None, **kwargs) -> Mapping[str, bool | None]:
        resp = {}
        if "takeoff" in command:
            if self.isFlying:
                resp["takeoff"] = "already flying"
            else:
                self.my_tello.takeoff()
                resp["takeoff"] = "taking off"
                self.isFlying = True
        if "land" in command:
            if self.isFlying:
                resp["land"] = "landing"
                self.my_tello.land()
                self.isFlying = False
            else:
                resp["land"] = "already on ground"
        if "pic" in command:
            save_as = command["pic"] + ".png"
            cv2.imwrite(save_as, self.frame_read.frame)
            resp["pic"] = "picture taken"
        if "flip" in command:
            if self.isFlying:
                self.my_tello.flip()
                resp["flip"] = "was it cool"
            else:
                self.my_tello.takeoff()
                resp["takeoff"] = "taking off"
                self.isFlying = True
                self.my_tello.flip_forward()
                resp["flip"] = "was it cool"
                resp["land"] = "landing"
                self.my_tello.land()
                self.isFlying = False
        
        # return
        return resp

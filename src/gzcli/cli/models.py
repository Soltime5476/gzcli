"""Defines the data models used interally by the gzctf cli"""

from pathlib import Path
from typing import Annotated, Literal, Optional
from gzcli.api.models.edit import (
    ChallengeCategory,
    ChallengeNetworkMode,
    ChallengeUpdateModel,
)
from pydantic import BaseModel, Field, field_serializer, model_serializer, model_validator

ChallengeAttachmentType = Literal["file", "archive", "remote"]

class ChallengeScoring(BaseModel):
    difficulty: float = Field(gt=0.0, le=5.0, default=1.0)
    basePoints: Optional[int] = Field(gt=0, default=500, serialization_alias="originalScore")
    minScoreRatio: Optional[float] = Field(ge=0.0, le=1.0, default=0.2, serialization_alias="minScoreRate")
    bloodBonus: Optional[bool] = Field(default=True, serialization_alias="disableBloodBonus")

    @field_serializer("bloodBonus")
    def serialize_blood_bonus(self, value: Optional[bool]) -> bool:
        return not value if value is not None else False


class InstanceLimits(BaseModel):
    cpu: Optional[int] = Field(default=None, ge=1, le=1024, serialization_alias="cpuCount")
    memory: Optional[int] = Field(default=None, ge=32, le=1048576, serialization_alias="memoryLimit")
    storage: Optional[int] = Field(default=None, ge=0, le=1048576, serialization_alias="storageLimit")
    

class FileAttachment(BaseModel):
    type: Literal["file"]
    path: Path


class ArchiveAttachment(BaseModel):
    type: Literal["archive"]
    path: Path
    name: str = "chall.zip"


class RemoteAttachment(BaseModel):
    type: Literal["remote"]
    path: str


ChallengeAttachment = Annotated[
    FileAttachment | ArchiveAttachment | RemoteAttachment,
    Field(discriminator="type"),
]


class ChallengeBuildScripts(BaseModel):
    pass


class ChallengeContainerProperties(BaseModel):
    image: str = Field(serialization_alias="containerImage")
    servicePort: int = Field(ge=1, le=65535, serialization_alias="exposePort")
    networkMode: Optional[ChallengeNetworkMode] = "Open"
    enableTrafficCapture: Optional[bool] = None
    limits: Optional[InstanceLimits] = None

    @model_serializer(mode="wrap")
    def serialize_model(self, handler) -> dict:
        """dump a flat dict with no nesting on InstanceLimits for API requests"""
        flat_obj = handler(self)
        # merge inner limits dict into top level keys
        instance_limits = flat_obj.pop("limits", None)
        if instance_limits:
            flat_obj.update(instance_limits)
        return flat_obj


class BaseDeployment(BaseModel):
    scripts: Optional[ChallengeBuildScripts] = None


class BaseContainerDeployment(BaseDeployment):
    containers: ChallengeContainerProperties
    attachment: Optional[ChallengeAttachment] = None


class StaticContainerDeployment(BaseContainerDeployment):
    deploymentType: Literal["StaticContainer"]


class DynamicContainerDeployment(BaseContainerDeployment):
    deploymentType: Literal["DynamicContainer"]


class StaticAttachmentDeployment(BaseDeployment):
    deploymentType: Literal["StaticAttachment"]
    attachment: ChallengeAttachment


class DynamicAttachmentItem(BaseModel):
    flag: str = Field(min_length=1, max_length=127)
    attachment: ChallengeAttachment


class DynamicAttachmentDeployment(BaseDeployment):
    deploymentType: Literal["DynamicAttachment"]
    attachments: list[DynamicAttachmentItem] = Field(min_length=1)


ChallengeDeployment = Annotated[
    StaticAttachmentDeployment
    | StaticContainerDeployment
    | DynamicAttachmentDeployment
    | DynamicContainerDeployment,
    Field(discriminator="deploymentType"),
]


class ChallengeSpec(BaseModel):
    title: str = Field(min_length=1)
    deployment: ChallengeDeployment
    scoring: ChallengeScoring
    category: ChallengeCategory
    flag: Optional[list[str]] = None
    author: Optional[str] = None
    description: Optional[str] = Field(default=None, max_length=8192)
    prerequisites: Optional[list] = None
    hidden: Optional[bool] = False
    maxAttempts: Optional[int] = None
    hints: Optional[list[str]] = None

    @model_validator(mode="after")
    def validate_flags(self):
        if isinstance(self.deployment, DynamicAttachmentDeployment):
            if self.flag:
                raise ValueError(
                    "DynamicAttachment challenges must define flags per item in deployment.attachments, "
                    "not in the top-level flag field"
                )
        else:
            if not self.flag:
                raise ValueError(
                    f"{self.deployment.deploymentType} requires at least one flag"
                )
            if isinstance(self.deployment, DynamicContainerDeployment) and len(self.flag) != 1:
                raise ValueError("DynamicContainer requires exactly one flag template")
        return self

    def is_dynamic_deployment(self):
        return "dynamic" in self.deployment.deploymentType.lower()

    def serialize_update_request(self) -> ChallengeUpdateModel:
        """convert the challenge spec to API request model"""
        data = {
            "content": self.description,
            "hints": self.hints,
            "submissionLimit": self.maxAttempts,
            **self.scoring.model_dump(by_alias=True),
        }
        if isinstance(self.deployment, BaseContainerDeployment):
            data.update(self.deployment.containers.model_dump(by_alias=True))
        if isinstance(self.deployment, DynamicContainerDeployment) and self.flag:
            data["flagTemplate"] = self.flag[0]
        return ChallengeUpdateModel.model_validate(data)


class GameSpec:
    def __init__(self):
        pass

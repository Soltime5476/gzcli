"""Defines the data models used interally by the gzctf cli"""

from typing import Literal, Optional
from gzcli.api.models.edit import (
    ChallengeCategory,
    ChallengeType,
    ChallengeNetworkMode,
    ChallengeUpdateModel
)
from pydantic import BaseModel, Field, field_serializer, model_serializer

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
    

class ChallengeAttachment(BaseModel):
    type: ChallengeAttachmentType
    path: str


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


class ChallengeDeployment(BaseModel):
    deploymentType: ChallengeType
    attachment: Optional[list[ChallengeAttachment]] = None
    scripts: Optional[ChallengeBuildScripts] = None
    containers: Optional[ChallengeContainerProperties] = None


class ChallengeSpec(BaseModel):
    title: str = Field(min_length=1)
    deployment: ChallengeDeployment
    flag: list[str]
    scoring: ChallengeScoring
    category: ChallengeCategory
    author: Optional[str] = None
    description: Optional[str] = Field(max_length=8192)
    prerequisites: Optional[list] = None
    hidden: Optional[bool] = False
    maxAttempts: Optional[int] = None
    hints: Optional[list[str]] = None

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
        if self.deployment.containers is not None:
            data.update(self.deployment.containers.model_dump(by_alias=True))
        return ChallengeUpdateModel.model_validate(data)


class GameSpec:
    def __init__(self):
        pass

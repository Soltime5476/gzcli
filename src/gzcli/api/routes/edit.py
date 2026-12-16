from gzcli.api.core import APIGroup
from gzcli.api.models.edit import (
    AttachmentCreateModel,
    ChallengeEditDetailModel,
    ChallengeInfoModel,
    ChallengeUpdateModel,
    FlagCreateModel,
)


class EditAPI(APIGroup):
    def add_challenge(
        self, game_id: int, body: ChallengeInfoModel
    ) -> ChallengeEditDetailModel:
        """
        API wrapper for `/api/edit/games/{id}/challenges/`
        docs: https://gzctf.gzti.me/scalar.html#tag/edit/POST/api/edit/games/{id}/challenges
        """
        resp = self._http.post(
            f"/api/edit/games/{game_id}/challenges/",
            json=body.model_dump(exclude_none=True),
        )
        return ChallengeEditDetailModel.model_validate(resp.json())

    def get_challenge(
        self, game_id: int, challenge_id: int
    ) -> ChallengeEditDetailModel:
        """
        API wrapper for `/api/edit/games/{id}/challenges/{cId}`
        docs: https://gzctf.gzti.me/scalar.html#tag/edit/GET/api/edit/games/{id}/challenges/{cId}
        """
        resp = self._http.get(f"/api/edit/games/{game_id}/challenges/{challenge_id}")
        return ChallengeEditDetailModel.model_validate(resp.json())

    def update_challenge_info(
        self, game_id: int, challenge_id: int, body: ChallengeUpdateModel
    ) -> ChallengeEditDetailModel:
        """
        API wrapper for `/api/edit/games/{id}/challenges/{cId}`
        docs: https://gzctf.gzti.me/scalar.html#tag/edit/PUT/api/edit/games/{id}/challenges/{cId}
        """
        resp = self._http.put(
            f"/api/edit/games/{game_id}/challenges/{challenge_id}",
            json=body.model_dump(exclude_none=True),
        )
        return ChallengeEditDetailModel.model_validate(resp.json())

    def update_challenge_attachments(
        self, game_id: int, challenge_id: int, body: AttachmentCreateModel
    ):
        """
        API wrapper for `/api/edit/games/{id}/challenges/{cId}/attachment`
        docs: https://gzctf.gzti.me/scalar.html#tag/edit/POST/api/edit/games/{id}/challenges/{cId}/attachment
        """
        return self._http.post(
            f"/api/edit/games/{game_id}/challenges/{challenge_id}/attachment",
            json=body.model_dump(exclude_none=True),
        )

    def add_challenge_flags(
        self, game_id: int, challenge_id: int, body: list[FlagCreateModel]
    ):
        """
        API wrapper for `/api/edit/games/{id}/challenges/{cId}/flags`
        docs: https://gzctf.gzti.me/scalar.html#tag/edit/POST/api/edit/games/{id}/challenges/{cId}/flags
        """
        return self._http.post(
            f"/api/edit/games/{game_id}/challenges/{challenge_id}/flags",
            json=[flag.model_dump(exclude_none=True) for flag in body],
        )

    def remove_challenge_flag(
        self, game_id: int, challenge_id: int, flag_id: int
    ):
        """
        API wrapper for `/api/edit/games/{id}/challenges/{cId}/flags/{fId}`
        docs: https://gzctf.gzti.me/scalar.html#tag/edit/DELETE/api/edit/games/{id}/challenges/{cId}/flags/{fId}
        """
        return self._http.delete(
            f"/api/edit/games/{game_id}/challenges/{challenge_id}/flags/{flag_id}"
        )

"""Authoritative Momo orchestration registry builder (`build_momo_registry`)."""
from __future__ import annotations

from ...registry import MonetRegistry
from .acts_0_to_2 import register_acts_0_to_2
from .acts_3_to_5 import register_acts_3_to_5
from .assets import register_momo_assets
from .cast import register_momo_cast


def build_momo_registry(*, freeze: bool = False) -> MonetRegistry:
    """Builds the complete Momo registry in strict register-before-reference order."""
    reg = MonetRegistry(
        project_id="momo",
        title="《寞寞（Momo）》 玩家输入本位全量剧情与人物编排注册表",
        version="0.1.0",
    )
    register_momo_assets(reg)
    register_momo_cast(reg)
    register_acts_0_to_2(reg)
    register_acts_3_to_5(reg)
    if freeze:
        reg.freeze()
    return reg

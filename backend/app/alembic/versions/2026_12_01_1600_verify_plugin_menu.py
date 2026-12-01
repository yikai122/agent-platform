"""名单核验插件菜单：目录 + 作业列表页（M1 探针）

Revision ID: e7f8a9b0c1d2
Revises: e0f1a2b3c4d5
Create Date: 2026-12-01 16:00:00

只创建菜单，不建业务表；目录与页面首次访问超管可见（is_superuser 绕过角色绑定）。
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import context, op

revision: str = "e7f8a9b0c1d2"
down_revision: str | None = "e0f1a2b3c4d5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MENU_UUIDS = ("verify-menu", "verify-menu-list")


def _now() -> datetime:
    return datetime.now(UTC)


def _insert_menu(bind: sa.Connection, menu: sa.Table, values: dict) -> int | None:
    existing = bind.execute(sa.select(menu.c.id).where(menu.c.uuid == values["uuid"]).limit(1)).first()
    if existing:
        return existing.id
    result = bind.execute(
        menu.insert().values(
            uuid=values["uuid"],
            name=values["name"],
            type=values["type"],
            order=values["order"],
            permission=values.get("permission"),
            icon=values.get("icon"),
            route_name=values.get("route_name"),
            route_path=values.get("route_path"),
            component_path=values.get("component_path"),
            redirect=values.get("redirect"),
            hidden=values.get("hidden", False),
            keep_alive=values.get("keep_alive", True),
            always_show=values.get("always_show", False),
            title=values.get("title"),
            params=None,
            affix=False,
            link=None,
            is_iframe=False,
            is_hide_tab=values.get("is_hide_tab", False),
            active_path=None,
            show_badge=False,
            show_text_badge=None,
            scope="web",
            status=0,
            description=values.get("description"),
            parent_id=values.get("parent_id"),
            is_deleted=False,
            created_time=_now(),
            updated_time=_now(),
        )
    )
    return result.inserted_primary_key[0]


def upgrade() -> None:
    if context.is_offline_mode():
        return
    bind = op.get_bind()
    metadata = sa.MetaData()
    menu = sa.Table("sys_menu", metadata, autoload_with=bind)

    directory_id = _insert_menu(
        bind,
        menu,
        {
            "uuid": "verify-menu",
            "name": "名单核验",
            "type": 1,
            "order": 7,
            "icon": "ri:shield-check-line",
            "route_name": "Verify",
            "route_path": "/verify",
            "redirect": "/verify/list",
            "title": "名单核验",
            "description": "GLEIF 名单逐行核验",
        },
    )
    if directory_id is None:
        return

    _insert_menu(
        bind,
        menu,
        {
            "uuid": "verify-menu-list",
            "name": "作业列表",
            "type": 2,
            "order": 1,
            "permission": "module_verify:job:query",
            "icon": "ri:file-list-3-line",
            "route_name": "VerifyList",
            "route_path": "/verify/list",
            "component_path": "module_verify/list/index",
            "title": "作业列表",
            "description": "上传名单、查看作业与行结果",
            "parent_id": directory_id,
            "keep_alive": True,
            "always_show": True,
        },
    )


def downgrade() -> None:
    if context.is_offline_mode():
        return
    bind = op.get_bind()
    metadata = sa.MetaData()
    menu = sa.Table("sys_menu", metadata, autoload_with=bind)
    role_menu = sa.Table("sys_role_menus", metadata, autoload_with=bind)

    menu_ids = [
        row.id
        for row in bind.execute(sa.select(menu.c.id).where(menu.c.uuid.in_(MENU_UUIDS))).all()
    ]
    if menu_ids:
        bind.execute(role_menu.delete().where(role_menu.c.menu_id.in_(menu_ids)))
        bind.execute(menu.delete().where(menu.c.id.in_(menu_ids)))

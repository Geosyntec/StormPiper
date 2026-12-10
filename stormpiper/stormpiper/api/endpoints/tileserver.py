from io import BytesIO
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse, StreamingResponse

from stormpiper.apps.supersafe.users import user_role_ge_reader
from stormpiper.earth_engine import get_tile_registry

router = APIRouter(dependencies=[Depends(user_role_ge_reader)])
Subdomain = Literal["a", "b", "c", "d"]


@router.get("/redirect/{tilename}/{z}/{x}/{y}/{s}")
async def get_tile_zxy_redirect(
    tilename: str,
    z: int,
    x: int,
    y: int,
    s: Subdomain = "a",
    tile_registry: dict = Depends(get_tile_registry),
) -> RedirectResponse:  # pragma: no cover
    url = tile_registry.get(tilename, "").format(**dict(x=x, y=y, z=z, s=s))

    if not url:
        raise HTTPException(status_code=404, detail=f"tile {tilename} not found")

    return RedirectResponse(url)


@router.get("/{tilename}/{z}/{x}/{y}/{s}")
async def get_tile_file_zxy(
    request: Request,
    tilename: str,
    z: int,
    x: int,
    y: int,
    s: Subdomain = "a",
    tile_registry: dict = Depends(get_tile_registry),
) -> StreamingResponse:  # pragma: no cover
    url = tile_registry.get(tilename, "").format(**dict(x=x, y=y, z=z, s=s))

    if not url:
        raise HTTPException(status_code=404, detail=f"tile {tilename} not found")

    tileserver_session = request.state.sessions["tileserver_session"]

    async with tileserver_session.get(url, allow_redirects=False) as response:
        media_type = response.headers["content-type"]
        content = await response.read()

    return StreamingResponse(
        BytesIO(content),
        media_type=media_type,
        headers={"Connection": "keep-alive", "Cache-Control": "max-age=86400"},
    )

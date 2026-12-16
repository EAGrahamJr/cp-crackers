"""Minimal Home Assistant REST client. Standard library only."""
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol, runtime_checkable


class HAError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class EntityState:
    entity_id: str
    state: str
    changed: datetime
    attributes: dict[str, Any] | None = None


@runtime_checkable
class Entity(Protocol):
    @property
    def entity_id(self) -> str:
        ...

    @property
    def domain(self) -> str:
        ...


@dataclass(frozen=True, slots=True)
class Light:
    name: str
    is_group: bool = False

    @property
    def domain(self) -> str:
        return "light"

    @property
    def entity_id(self) -> str:
        return f"{self.domain}.{self.name}"


@dataclass(frozen=True, slots=True)
class Scene:
    name: str

    @property
    def domain(self) -> str:
        return "scene"

    @property
    def entity_id(self) -> str:
        return f"{self.domain}.{self.name}"


@dataclass(frozen=True, slots=True)
class Switch:
    name: str

    @property
    def domain(self) -> str:
        return "switch"

    @property
    def entity_id(self) -> str:
        return f"{self.domain}.{self.name}"


@dataclass(frozen=True, slots=True)
class Sensor:
    name: str

    @property
    def domain(self) -> str:
        return "sensor"

    @property
    def entity_id(self) -> str:
        return f"{self.domain}.{self.name}"


@dataclass(frozen=True, slots=True)
class Select:
    name: str
    options: tuple[str, ...] = ()

    @property
    def domain(self) -> str:
        return "select"

    @property
    def entity_id(self) -> str:
        return f"{self.domain}.{self.name}"


@dataclass(frozen=True, slots=True)
class MediaPlayer:
    name: str

    @property
    def domain(self) -> str:
        return "media_player"

    @property
    def entity_id(self) -> str:
        return f"{self.domain}.{self.name}"


class MiniAssistant:
    """A small-footprint Home Assistant REST client that only uses the standard libraries.
    """
    def __init__(
        self,
        url: str | None = None,
        token: str | None = None,
        timeout: int = 10,
    ) -> None:
        self.url = (url or os.environ["HA_URL"]).rstrip("/")
        self.token = token or os.environ["HA_TOKEN"]
        self.timeout = timeout

    def _request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
    ) -> Any:
        req = urllib.request.Request(
            f"{self.url}/api/{path}",
            data=json.dumps(body).encode() if body is not None else None,
            method=method,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            raise HAError(f"HTTP {e.code} for {path}") from e
        except urllib.error.URLError as e:
            raise HAError(f"Cannot reach {self.url}: {e.reason}") from e
        # whatever else, wrapped in HAError
        except Exception as e:
            raise HAError(f"Unexpected error for {path}: {e}") from e

    # --- read ---
    def config(self) -> dict[str, Any]:
        return self._request("GET", "config")

    def states(self, domain: str | None = None) -> list[EntityState]:
        states = [self._parse_state(state) for state in self._request("GET", "states")]
        if domain:
            states = [state for state in states if state.entity_id.startswith(domain + ".")]
        return states

    def state(self, domain: str | Entity, entity_id: str | None = None) -> EntityState:
        if isinstance(domain, Entity):
            entity_id = domain.entity_id
        elif entity_id is None:
            entity_id = domain
        elif "." not in entity_id:
            entity_id = f"{domain}.{entity_id}"
        return self._parse_state(self._request("GET", f"states/{entity_id}"))

    def _parse_state(self, data: dict[str, Any]) -> EntityState:
        changed = data["last_changed"]
        if changed.endswith("Z"):
            changed = f"{changed[:-1]}+00:00"
        attributes = data.get("attributes")
        return EntityState(
            entity_id=data["entity_id"],
            state=data["state"],
            changed=datetime.fromisoformat(changed),
            attributes=attributes if isinstance(attributes, dict) else None,
        )

    def _parse_service_states(self, data: Any) -> list[EntityState]:
        if not isinstance(data, list):
            return []
        return [self._parse_state(state) for state in data]

    def services(self) -> list[dict[str, Any]]:
        return self._request("GET", "services")

    def history(self, entity_id: str, hours: int = 24) -> list[dict[str, Any]]:
        start = datetime.now(UTC) - timedelta(hours=hours)
        ts = urllib.parse.quote(start.isoformat())
        q = urllib.parse.urlencode(
            {"filter_entity_id": entity_id, "minimal_response": "", "no_attributes": ""}
        )
        data = self._request("GET", f"history/period/{ts}?{q}")
        return data[0] if data else []

    # --- write ---
    def call_service(
        self,
        domain: str,
        service: str,
        entity_id: str,
        **data: Any,
    ) -> list[EntityState]:
        return self.call_entity_service(
            f"{domain}.{entity_id}" if "." not in entity_id else entity_id,
            "homeassistant",
            service,
            data,
        )

    def call_entity_service(
        self,
        entity: str | Entity,
        service_type: str,
        service_command: str,
        extra_data: dict[str, Any] | None = None,
    ) -> list[EntityState]:
        entity_id = entity.entity_id if isinstance(entity, Entity) else entity
        payload = {"entity_id": entity_id, **(extra_data or {})}
        response = self._request(
            "POST",
            f"services/{service_type}/{service_command}",
            payload,
        )
        return self._parse_service_states(response)

    def turn(self, entity: Entity, on: bool) -> list[EntityState]:
        return self.call_entity_service(
            entity,
            "homeassistant",
            "turn_on" if on else "turn_off",
        )

    def set_light_level(self, light: Light, level: int) -> list[EntityState]:
        if level <= 0:
            return self.turn(light, False)
        brightness = round(level * 255 / 100)
        brightness = max(1, min(255, brightness))
        return self.call_entity_service(
            light,
            "homeassistant",
            "turn_on",
            {"brightness": brightness},
        )

    def light(self, name: str) -> Light:
        return Light(name)

    def group(self, name: str) -> Light:
        return Light(name, is_group=True)

    def scene(self, name: str) -> Scene:
        return Scene(name)

    def switch(self, name: str) -> Switch:
        return Switch(name)

    def sensor(self, name: str) -> Sensor:
        return Sensor(name)

    def select(self, name: str, options: tuple[str, ...] = ()) -> Select:
        return Select(name, options)

    def media(self, name: str) -> MediaPlayer:
        return MediaPlayer(name)

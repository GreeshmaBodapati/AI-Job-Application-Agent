"""Configuration for the Job Application Agent.

Every setting is read from environment variables so that no credential is ever
hardcoded (Requirements 8.4 and 11.1). Target roles and locations have safe
defaults matching Requirements 2.1 and 2.2, and both can be overridden through
environment variables. Nothing in this module ever prints or logs a secret.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

#: The only AI providers the agent supports, selected through AI_PROVIDER.
AI_PROVIDERS = ("openai", "gemini", "anthropic")

#: Environment variable that holds the credential for each provider.
PROVIDER_API_KEY_ENV_VARS = {
    "openai": "OPENAI_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
}

#: Fallback model per provider when AI_MODEL is unset. The AI Service Module
#: combines provider and model into the LiteLLM model string.
DEFAULT_AI_MODELS = {
    "openai": "gpt-4o-mini",
    "gemini": "gemini-1.5-flash",
    "anthropic": "claude-3-5-haiku-latest",
}

#: Provider prefixes that LiteLLM expects in its model strings.
LITELLM_PROVIDER_PREFIXES = {
    "openai": "",  # OpenAI model names are used as-is.
    "gemini": "gemini/",
    "anthropic": "anthropic/",
}

#: Every Job Source API the agent knows about. ENABLED_JOB_APIS selects the
#: subset that takes part in a search (Requirement 1.9).
ALL_JOB_APIS = ("youth4work", "adzuna", "greenhouse", "lever", "ashby")

DEFAULT_ENABLED_JOB_APIS = "youth4work,adzuna,greenhouse,lever,ashby"

#: Target roles for the candidate (Requirement 2.1).
DEFAULT_TARGET_ROLES = (
    "Python Developer",
    "Python Intern",
    "Junior Python Developer",
    "Data Analyst",
    "Machine Learning Intern",
)

#: Search locations: India plus remote opportunities (Requirement 2.2).
DEFAULT_TARGET_LOCATIONS = (
    "India",
    "Remote",
)

#: Adzuna is queried against its India endpoint by default.
DEFAULT_ADZUNA_COUNTRY = "in"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _parse_roles(raw: str) -> tuple:
    """Turn a comma-separated environment value into target roles.

    Roles keep their original casing because they are sent to job APIs as
    search keywords; empty entries are dropped.
    """
    items = [part.strip() for part in raw.split(",")]
    return tuple(item for item in items if item)


def _normalize_provider(raw: str) -> str:
    provider = raw.strip().lower()
    if provider not in AI_PROVIDERS:
        allowed = ", ".join(AI_PROVIDERS)
        raise ValueError(
            "Invalid AI_PROVIDER '{}'. Set AI_PROVIDER to one of: {}.".format(
                raw, allowed
            )
        )
    return provider


# ---------------------------------------------------------------------------
# Configuration object
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class AppConfig:
    """Snapshot of the environment-driven configuration.

    The object holds no secrets. API keys are fetched on demand through
    :func:`get_api_key` so they never sit in a long-lived, printable object.
    """

    ai_provider: str
    ai_model: str
    enabled_job_apis: tuple
    target_roles: tuple
    target_locations: tuple
    adzuna_country: str
    # Which credential variables were present when the snapshot was built.
    # Only booleans are kept, so no credential value can ever leak from the
    # config object itself (Requirement 11.1).
    _credential_flags: dict = field(default=None, repr=False, compare=False)

    def is_job_api_enabled(self, api_name: str) -> bool:
        """Return True when a Job Source API participates in searches."""
        return api_name.strip().lower() in self.enabled_job_apis

    def _credential_present(self, env_var: str) -> bool:
        if self._credential_flags is not None:
            return bool(self._credential_flags.get(env_var))
        return bool(os.environ.get(env_var))

    def missing_api_key_env_var(self) -> str:
        """Return the name of the missing credential variable, or None.

        The AI Service Module surfaces this name to the candidate instead of
        crashing (Requirement 8.5).
        """
        env_var = PROVIDER_API_KEY_ENV_VARS[self.ai_provider]
        if not self._credential_present(env_var):
            return env_var
        return None

    def adzuna_credentials_missing(self) -> tuple:
        """Return the Adzuna credential variable names that are unset."""
        return tuple(
            env_var
            for env_var in ("ADZUNA_APP_ID", "ADZUNA_APP_KEY")
            if not self._credential_present(env_var)
        )

    def litellm_model(self) -> str:
        """Return the model string LiteLLM expects for the configured provider."""
        prefix = LITELLM_PROVIDER_PREFIXES[self.ai_provider]
        return prefix + self.ai_model


def load_config(env=None) -> AppConfig:
    """Build the application configuration from environment variables.

    ``env`` defaults to ``os.environ`` and exists so tests can pass a plain
    mapping instead of mutating the real environment.
    """
    if env is None:
        env = os.environ

    provider_raw = env.get("AI_PROVIDER", AI_PROVIDERS[0])
    ai_provider = _normalize_provider(provider_raw)

    ai_model = env.get("AI_MODEL") or DEFAULT_AI_MODELS[ai_provider]

    enabled_raw = env.get("ENABLED_JOB_APIS", DEFAULT_ENABLED_JOB_APIS)
    enabled_apis = tuple(
        name.strip().lower()
        for name in enabled_raw.split(",")
        if name.strip()
    )

    roles_raw = env.get("TARGET_ROLES")
    if roles_raw is None:
        target_roles = DEFAULT_TARGET_ROLES
    else:
        target_roles = _parse_roles(roles_raw)

    locations_raw = env.get("TARGET_LOCATIONS")
    if locations_raw is None:
        target_locations = DEFAULT_TARGET_LOCATIONS
    else:
        target_locations = _parse_roles(locations_raw)

    adzuna_country = (env.get("ADZUNA_COUNTRY") or DEFAULT_ADZUNA_COUNTRY).strip()

    return AppConfig(
        ai_provider=ai_provider,
        ai_model=ai_model,
        enabled_job_apis=enabled_apis,
        target_roles=target_roles,
        target_locations=target_locations,
        adzuna_country=adzuna_country,
        _credential_flags={
            env_var: bool(env.get(env_var))
            for env_var in (
                "OPENAI_API_KEY",
                "GEMINI_API_KEY",
                "ANTHROPIC_API_KEY",
                "ADZUNA_APP_ID",
                "ADZUNA_APP_KEY",
            )
        },
    )


def get_api_key(provider: str, env=None) -> str:
    """Return the credential for a provider, or an empty string.

    The value is returned for immediate use by the AI Service Module and is
    never logged or stored by this module.
    """
    if env is None:
        env = os.environ
    env_var = PROVIDER_API_KEY_ENV_VARS[provider]
    return env.get(env_var, "")


def get_adzuna_credentials(env=None) -> dict:
    """Return the Adzuna credentials from environment variables.

    Missing values come back as empty strings; the caller reports which
    variable to set (Requirement 1.10).
    """
    if env is None:
        env = os.environ
    return {
        "app_id": env.get("ADZUNA_APP_ID", ""),
        "app_key": env.get("ADZUNA_APP_KEY", ""),
    }

from pydantic_settings import BaseSettings, SettingsConfigDict

# The signing key every dev checkout shares. It is published in this repository,
# so the application refuses to start on it unless debug is set explicitly
# (app.main); anyone who can read GitHub can otherwise forge any account's token.
DEV_SECRET_KEY = "dev-only-secret-change-me-in-production!"  # noqa: S105 - see above

# The feed-token key dev.sh and the test suite run on. Published like the one
# above, so a token sealed under it is sealed in name only; a deployment sets
# its own, and none is the default (design encrypt-fio-token D2).
DEV_FIO_TOKEN_KEY = "RcNS2f16NRFQXsKxOLtNxuSXRxd8ZuV95hunoqMOXuQ="  # noqa: S105 - see above


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="HEMA_SQUIRE_", env_file=".env")

    database_url: str = "sqlite:///./hema_squire.sqlite"
    secret_key: str = DEV_SECRET_KEY
    # set by dev.sh and the test suite; the only exemption from the startup
    # refusal above, and never set on a deployment
    debug: bool = False
    # the deployment Owner's account email; computed, never stored, so the
    # designation applies even when the account signs up after deployment
    owner_email: str = ""
    # Comma-separated account addresses whose tournaments print in GFS
    # Neohellenic, the house face; every other tournament prints in Crimson Pro
    # (app.typstprint.face_for). It covers the office's printouts and the
    # floor's alike. Kept here, never in the repository, which is public. Matched
    # against the Tournament Owner's address, so an owner who changes their
    # address has to be changed here too.
    house_font_owners: str = ""
    token_ttl_hours: int = 24 * 14
    email_outbox_dir: str = "./outbox"
    email_sender: str = "noreply@hemasquire.local"
    # the domain reserved for mail Squire will receive itself. No tournament's
    # contact address may be at it, so that a reply never comes back to Squire
    # (spec tournament-contact-email)
    mail_archive_domain: str = "mail.hemasquire.eu"
    # Mail delivery is chosen by configuration presence, not by a mode flag: a
    # set smtp_host means mail is real (app.mail.get_mailer). Unset — every dev
    # checkout — keeps the file outbox.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    # The origin the fencer-facing app is served from, without a trailing
    # slash. Messages carry links into it — a guest's manage link, a signup's
    # verification link — and the backend cannot learn it from a request the
    # scheduler never received. Required once mail is real (app.main); the
    # default is the Vite dev server, where the outbox is read by hand.
    public_base_url: str = "http://localhost:5173"
    # login/signup throttling (app.ratelimit); off only in the test suite, where
    # many requests legitimately come from one address inside one minute
    rate_limit_enabled: bool = True
    scheduler_enabled: bool = True
    scheduler_interval_seconds: int = 300
    # the retention pass (app.retention) deletes and blanks only when this is
    # on; off, it runs the same work, logs the counts and rolls it back, so the
    # first real run can be reviewed before anything is lost (design
    # data-retention, Migration Plan)
    retention_writes_enabled: bool = False
    # The Fernet key a bank feed token is sealed under before it is stored
    # (app.secretbox). Its own, not derived from secret_key, so replacing the
    # signing key does not lose the feeds and replacing this one signs nobody
    # out. Empty means this deployment cannot keep a feed token: recording one
    # is refused rather than stored readable (design encrypt-fio-token D2)
    fio_token_key: str = ""
    # startup recovery of operations a dead process left running (design D5);
    # off in the test suite, where the app boots against the configured
    # database while the tests themselves run on an in-memory one
    operations_sweep_enabled: bool = True
    # LLM reads imported tables (parse, match, dedup) and bank statements
    # other than Fio's, which have an exact parser (app.bank)
    anthropic_api_key: str = ""
    # an identity-linked key acts inside one workspace and the API demands its
    # id on every request (app.llm); an organisation key needs no id
    anthropic_workspace_id: str = ""
    llm_model: str = "anthropic:claude-sonnet-5"
    # service-account JSON for the Google Sheets export
    google_credentials_path: str = ""
    # fighters index auto-population at startup when empty (Decision 8)
    hr_auto_refresh: bool = True
    hr_fetch_delay_seconds: float = 0.3


settings = Settings()

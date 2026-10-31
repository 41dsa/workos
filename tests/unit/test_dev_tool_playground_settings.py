from infrastructure.config.settings import Settings


def test_dev_playground_on_in_development() -> None:
    settings = Settings(app_env="development", debug=False, enable_dev_tool_playground=False)
    assert settings.is_dev_tool_playground_enabled() is True


def test_dev_playground_forced_off_in_production() -> None:
    settings = Settings(app_env="production", debug=True, enable_dev_tool_playground=True)
    assert settings.is_dev_tool_playground_enabled() is False


def test_dev_playground_explicit_flag_in_local() -> None:
    settings = Settings(app_env="local", debug=False, enable_dev_tool_playground=True)
    assert settings.is_dev_tool_playground_enabled() is True

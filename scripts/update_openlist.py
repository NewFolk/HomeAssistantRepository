"""Existing CLI and Python entry points for the OpenList updater."""
from update_pinned_addon import main, plan, version

__all__ = ["main", "plan", "version"]

if __name__ == "__main__":
    main()

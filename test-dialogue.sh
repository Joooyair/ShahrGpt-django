#!/usr/bin/env sh
# Run the agent dialogue integration test inside the django container.
# Usage (from project root):  ./test-dialogue.sh
set -e
docker compose exec django python Web/manage.py test agent.tests.test_agent_dialogue_integration -v 2

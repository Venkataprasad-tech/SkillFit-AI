import asyncio

from app.ai.agents.graph_checkpointer import create_checkpointer


def test_postgres_checkpointer():
    async def run_checkpointer():
        async with create_checkpointer() as checkpointer:
            assert type(checkpointer).__name__ == "AsyncPostgresSaver"

            print()
            print("======================================")
            print("   POSTGRES CHECKPOINTER TEST")
            print("======================================")
            print()
            print(
                "Checkpointer type:",
                type(checkpointer).__name__,
            )
            print("PostgreSQL checkpointer: PASS")

    asyncio.run(run_checkpointer())
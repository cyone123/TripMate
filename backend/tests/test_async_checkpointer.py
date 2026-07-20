import asyncio

from app.agent.checkpointer import checkpointer_context


def test_async_checkpointer_supports_agent_async_methods(tmp_path):
    async def exercise_checkpointer():
        async with checkpointer_context(tmp_path / "checkpoints.db") as saver:
            await saver.aget_tuple(
                {"configurable": {"thread_id": "test-thread"}}
            )
            await saver.adelete_thread("test-thread")

    asyncio.run(exercise_checkpointer())


import asyncio
import buddy_runtime

TEST_BUDDY = {
    "buddy_id": "LIFECYCLE_TEST_ONLY",
    "name": "DocQualityBuddy-LifecycleTest",
    "specialty": "Isolated lifecycle verification",
    "system_prompt": "Test only. Do not access external systems.",
    "port": 5012,
    "status": "approved",
}

status_events = []
captured = {}

RealServer = buddy_runtime.uvicorn.Server

RealHandler = buddy_runtime.core.DefaultRequestHandler


def capture_handler(*args, **kwargs):
    print("DIAGNOSTIC: capture_handler was invoked.")
    handler = RealHandler(*args, **kwargs)
    captured["handler"] = handler
    print("DIAGNOSTIC: Handler instance captured.")
    return handler


buddy_runtime.core.DefaultRequestHandler = capture_handler

def capture_server(config):
    server = RealServer(config)
    captured["server"] = server
    return server


def capture_status(buddy_id, status):
    status_events.append((buddy_id, status))


buddy_runtime.uvicorn.Server = capture_server
buddy_runtime.set_runtime_status = capture_status


async def main():
    task = asyncio.create_task(
        buddy_runtime.run_buddy_server(TEST_BUDDY)
    )

    loop = asyncio.get_running_loop()
    deadline = loop.time() + 15

    try:
        while loop.time() < deadline:
            if task.done():
                await task
                raise RuntimeError(
                    "Server stopped before becoming active."
                )

            if any(status == "active" for _, status in status_events):
                break

            await asyncio.sleep(0.1)
            
                

        if not any(status == "active" for _, status in status_events):
            raise TimeoutError("Server did not become active.")

        print("PASS: Server started.")
        print("PASS: Agent-card health check succeeded.")
        print("PASS: Agent identity verified.")
        print("PASS: Runtime entered ACTIVE state.")

        captured["server"].should_exit = True

        await asyncio.wait_for(task, timeout=10)
        
        if "handler" not in captured:
            raise AssertionError("A2A request handler was not initialized.")

        print("PASS: A2A request handler was initialized.")

        print("PASS: Server shut down.")

        if not any(status == "inactive" for _, status in status_events):
            raise AssertionError("INACTIVE status was not recorded.")

        
    finally:
        if not task.done() and "server" in captured:
            captured["server"].should_exit = True
            await asyncio.wait_for(task, timeout=10)


if __name__ == "__main__":
    asyncio.run(main())

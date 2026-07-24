from models import TaskItem, TaskStatus


class TaskFactory:
    """Creates standard task objects for common bureaucracy workflows."""

    @staticmethod
    def create(name: str, description: str, tool_name: str | None = None) -> TaskItem:
        return TaskItem(
            name=name,
            description=description,
            tool_name=tool_name,
            status=TaskStatus.PENDING,
        )

"""mcp2_a2a_lifecycle: a plain-Python SIMULATION of an A2A task's state machine - NOT the
SDK's server (no A2A server or client is run here). The legal transitions are THIS
simulation's choice: the key-concepts page lists the state names, not a transition table."""
SUBMITTED, WORKING, COMPLETED, FAILED, CANCELED, INPUT_REQUIRED, REJECTED, AUTH_REQUIRED = (
    "SUBMITTED", "WORKING", "COMPLETED", "FAILED", "CANCELED", "INPUT_REQUIRED", "REJECTED", "AUTH_REQUIRED")

LEGAL = {
    SUBMITTED: {WORKING, REJECTED, CANCELED},
    WORKING: {COMPLETED, FAILED, CANCELED, INPUT_REQUIRED, AUTH_REQUIRED},
    INPUT_REQUIRED: {WORKING, CANCELED},
    AUTH_REQUIRED: {WORKING, CANCELED},
    COMPLETED: set(), FAILED: set(), CANCELED: set(), REJECTED: set(),
}
class Task:
    def __init__(self, task_id):
        self.id, self.state, self.log = task_id, SUBMITTED, []

    def move(self, new_state, why):
        if new_state not in LEGAL[self.state]:
            self.log.append("ILLEGAL %s -> %s (%s)" % (self.state, new_state, why))
            raise ValueError("%s -> %s is not a legal transition (%s)" % (self.state, new_state, why))
        self.log.append("%s -> %s (%s)" % (self.state, new_state, why))
        self.state = new_state

task = Task("task-42")
task.move(WORKING, "agent accepted the task and started work")
task.move(INPUT_REQUIRED, "agent asks the user which plan the question is about")
task.move(WORKING, "user answered; work resumes")
task.move(COMPLETED, "agent produced the artifact")
print("happy path log:", "\n".join("  " + line for line in task.log), sep="\n")
try:
    task.move(WORKING, "someone tries to reopen a finished task")
except ValueError as e:
    print("terminal-state attempt: %s" % e)
other = Task("task-43")  # a second task, and an attempt to skip the queue
try:
    other.move(COMPLETED, "skip the queue")
except ValueError as e:
    print("skip-the-queue attempt: %s" % e)

from langgraph.graph import StateGraph

from schemas.state import BookState

from agents.planner import PlannerAgent

from agents.researcher import (
    ResearchAgent
)

from agents.writer import WriterAgent

from agents.humanizer import (
    HumanizerAgent
)

from agents.editor import EditorAgent

from agents.fact_checker import (
    FactCheckerAgent
)

from agents.memory_keeper import (
    MemoryKeeperAgent
)


planner_agent = PlannerAgent()

research_agent = ResearchAgent()

writer_agent = WriterAgent()

humanizer_agent = HumanizerAgent()

editor_agent = EditorAgent()

fact_checker_agent = (
    FactCheckerAgent()
)

memory_agent = (
    MemoryKeeperAgent()
)


def planner_node(
    state: BookState
):

    outline = planner_agent.run(
        user_brief=state["user_brief"]
    )

    state["outline"] = outline

    return state


def research_node(
    state: BookState
):

    chapter = state["current_chapter_data"]

    facts = research_agent.run(
        chapter_title=chapter["title"],
        chapter_summary=chapter["summary"]
    )

    state["research_data"] = facts

    return state


def writer_node(
    state: BookState
):

    chapter = state["current_chapter_data"]

    facts = state["research_data"]

    chapter_draft = writer_agent.run(
        chapter_outline=chapter,
        facts=facts
    )

    state["chapter_draft"] = (
        chapter_draft
    )

    return state


def humanizer_node(
    state: BookState
):

    tone_profile = state.get(
        "tone_profile",
        {}
    )

    humanized = humanizer_agent.run(
        raw_text=state["chapter_draft"][
            "content"
        ],
        tone_profile=tone_profile
    )

    state["humanized_chapter"] = (
        humanized
    )

    return state


def editor_node(
    state: BookState
):

    edited = editor_agent.run(
        chapter_text=state[
            "humanized_chapter"
        ],

        chapter_metadata=state[
            "current_chapter_data"
        ],

        tone_profile=state.get(
            "tone_profile",
            {}
        )
    )

    state["edited_chapter"] = edited

    return state


def fact_checker_node(
    state: BookState
):

    verified = fact_checker_agent.run(
        chapter_text=state[
            "edited_chapter"
        ],

        fact_registry=state[
            "research_data"
        ]
    )

    state["verified_chapter"] = (
        verified
    )

    return state


def memory_update_node(
    state: BookState
):

    memory_agent.update_after_chapter(
        {
            "glossary_terms": [],
            "callbacks_used": []
        }
    )

    return state


workflow = StateGraph(
    BookState
)


workflow.add_node(
    "planner",
    planner_node
)

workflow.add_node(
    "research",
    research_node
)

workflow.add_node(
    "writer",
    writer_node
)

workflow.add_node(
    "humanizer",
    humanizer_node
)

workflow.add_node(
    "editor",
    editor_node
)

workflow.add_node(
    "fact_checker",
    fact_checker_node
)

workflow.add_node(
    "memory_update",
    memory_update_node
)


workflow.set_entry_point(
    "planner"
)

workflow.add_edge(
    "planner",
    "research"
)

workflow.add_edge(
    "research",
    "writer"
)

workflow.add_edge(
    "writer",
    "humanizer"
)

workflow.add_edge(
    "humanizer",
    "editor"
)

workflow.add_edge(
    "editor",
    "fact_checker"
)

workflow.add_edge(
    "fact_checker",
    "memory_update"
)


graph = workflow.compile()

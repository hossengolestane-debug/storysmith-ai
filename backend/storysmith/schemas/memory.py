"""Structured memory extracted after a chapter is accepted."""

from __future__ import annotations

from pydantic import BaseModel, Field


class MemoryEvent(BaseModel):
    summary: str = ""
    story_day: int | None = None
    location: str | None = None
    characters: list[str] = Field(default_factory=list)


class NewFact(BaseModel):
    subject: str = ""
    fact: str = ""
    importance: int = 5
    permanent: bool = False


class CharacterChange(BaseModel):
    character: str = ""
    field: str = ""
    before: str | None = None
    after: str = ""
    justification: str = ""


class RelationshipChange(BaseModel):
    from_character: str = ""
    to_character: str = ""
    trust_delta: int = 0
    attraction_delta: int = 0
    conflict_delta: int = 0
    respect_delta: int = 0
    fear_delta: int = 0
    intimacy_delta: int = 0
    note: str = ""


class ObjectState(BaseModel):
    name: str = ""
    location: str | None = None
    owner: str | None = None
    status: str | None = None
    note: str = ""


class SecretUpdate(BaseModel):
    title: str = ""
    content: str = ""
    known_by: list[str] = Field(default_factory=list)
    revealed: bool = False


class LocationUpdate(BaseModel):
    name: str = ""
    description: str = ""


class UnresolvedQuestion(BaseModel):
    question: str = ""
    importance: int = 5


class ForeshadowSeed(BaseModel):
    description: str = ""
    planted: bool = True


class ExtractedMemory(BaseModel):
    events: list[MemoryEvent] = Field(default_factory=list)
    new_facts: list[NewFact] = Field(default_factory=list)
    character_changes: list[CharacterChange] = Field(default_factory=list)
    relationship_changes: list[RelationshipChange] = Field(default_factory=list)
    objects: list[ObjectState] = Field(default_factory=list)
    secrets: list[SecretUpdate] = Field(default_factory=list)
    locations: list[LocationUpdate] = Field(default_factory=list)
    unresolved_questions: list[UnresolvedQuestion] = Field(default_factory=list)
    foreshadowing: list[ForeshadowSeed] = Field(default_factory=list)
    scene_summary: str = ""
    chapter_summary: str = ""


class IdeaProposal(BaseModel):
    premise: str = ""
    central_conflict: str = ""
    themes: list[str] = Field(default_factory=list)
    character_possibilities: list[str] = Field(default_factory=list)
    ending_directions: list[str] = Field(default_factory=list)
    note: str = "These are proposals only. StorySmith will not generate the book from this idea."

# Your views over time

Part of the [writing screen](README.md). What you have said about the topic that
this note is, in Details, above what AI found. It follows the
[design](../../../../docs/design/screens/views/README.md). The list comes from
the [graph module](../../../../server/sonder/graph/topic_views.md).

## The files

- [TopicViews.tsx](TopicViews.tsx): the section and its states.
- [useTopicViews.ts](useTopicViews.ts): reading it again while the panel is open.
- [topicViewApi.ts](topicViewApi.ts): the calls.

## Rules that must stay true

1. Every view looks the same. Nothing is ranked, marked as newest or called a
   change of mind.
2. A topic with no views shows nothing, also while loading.

## Decisions

- Pressing the words of this note shows the paragraph. Words from elsewhere are
  a link, so they can also be opened in a new tab.
- "Not my view" can be undone while the panel is open.
- A journal page does not show the section.

## Tests

[TopicViews.test.tsx](TopicViews.test.tsx), and
[topic-views.spec.ts](../../../e2e/topic-views.spec.ts) for CLAM-7 and CLAM-8.

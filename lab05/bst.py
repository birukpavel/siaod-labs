"""Бинарное дерево поиска с уникальными целочисленными ключами."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass


@dataclass
class Node:
    """Узел дерева и ссылки на его детей."""

    key: int
    left: Node | None = None
    right: Node | None = None


def _locate(root: Node | None, key: int) -> tuple[Node | None, Node | None]:
    """Вернуть родителя и узел либо родителя свободной позиции."""
    parent = None
    node = root
    while node is not None and node.key != key:
        parent = node
        node = node.left if key < node.key else node.right
    return parent, node


class BST:
    """Для каждого узла ключи слева меньше его ключа, справа больше."""

    def __init__(self) -> None:
        self.root: Node | None = None
        self._size = 0

    def insert(self, key: int) -> None:
        """Вставить ключ в свободную позицию. Дубликат игнорируется."""
        parent, node = _locate(self.root, key)
        if node is not None:
            return

        leaf = Node(key)
        if parent is None:
            self.root = leaf
        elif key < parent.key:
            parent.left = leaf
        else:
            parent.right = leaf
        self._size += 1

    def search(self, key: int) -> bool:
        """Проверить наличие ключа."""
        _, node = _locate(self.root, key)
        return node is not None

    def delete(self, key: int) -> None:
        """Удалить ключ, при двух детях заменив его преемником."""
        parent, node = _locate(self.root, key)
        if node is None:
            return

        if node.left is not None and node.right is not None:
            parent, successor = node, node.right
            while successor.left is not None:
                parent, successor = successor, successor.left
            node.key = successor.key
            node = successor

        child = node.left if node.left is not None else node.right
        if parent is None:
            self.root = child
        elif parent.left is node:
            parent.left = child
        else:
            parent.right = child
        self._size -= 1

    def in_order(self) -> list[int]:
        """Рекурсивный обход: лево, узел, право."""
        keys = []

        def visit(node: Node | None) -> None:
            if node is not None:
                visit(node.left)
                keys.append(node.key)
                visit(node.right)

        visit(self.root)
        return keys

    def pre_order(self) -> list[int]:
        """Рекурсивный обход: узел, лево, право."""
        keys = []

        def visit(node: Node | None) -> None:
            if node is not None:
                keys.append(node.key)
                visit(node.left)
                visit(node.right)

        visit(self.root)
        return keys

    def post_order(self) -> list[int]:
        """Рекурсивный обход: лево, право, узел."""
        keys = []

        def visit(node: Node | None) -> None:
            if node is not None:
                visit(node.left)
                visit(node.right)
                keys.append(node.key)

        visit(self.root)
        return keys

    def _levels(self):
        """Перебрать пары (узел, глубина) в порядке обхода в ширину."""
        if self.root is None:
            return
        queue = deque([(self.root, 0)])
        while queue:
            node, depth = queue.popleft()
            yield node, depth
            if node.left is not None:
                queue.append((node.left, depth + 1))
            if node.right is not None:
                queue.append((node.right, depth + 1))

    def level_order(self) -> list[int]:
        """Итеративный обход в ширину с очередью."""
        return [node.key for node, _ in self._levels()]

    def height(self) -> int:
        """Вернуть высоту в рёбрах. Для пустого дерева высота равна -1."""
        depth = -1
        for _, depth in self._levels():
            pass
        return depth

    def size(self) -> int:
        """Вернуть число узлов."""
        return self._size

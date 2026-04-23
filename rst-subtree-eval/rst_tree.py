"""
RST tree data structures and builders.

Supports two parser output formats:
- BU (bottom-up) parser: .dis files (two-column span/relation format)
- DMRST (top-down) parser: constituency string format
"""


class RSTNode:
    def __init__(self, textspan, relation, node_text, node_id, left_edus_txt, right_edus_txt):
        self.textspan = textspan
        self.relation = relation
        self.node_text = node_text
        self.node_id = node_id
        self.left_edus_txt = left_edus_txt
        self.right_edus_txt = right_edus_txt
        self.left_child = None
        self.right_child = None
        self.parent = None
        self.tree_code = ""
        self.node_type = ""

    def set_left_child(self, child):
        self.left_child = child

    def set_right_child(self, child):
        self.right_child = child

    def set_parent(self, parent):
        self.parent = parent

    def set_left_edu(self, txt):
        self.left_edus_txt = txt

    def set_right_edu(self, txt):
        self.right_edus_txt = txt

    def __str__(self, level=0):
        return self.relation

    def generate_tree_code(self):
        """Build a Mermaid flowchart string for https://mermaid.live/"""
        self.tree_code = "flowchart TD"

        def _walk(node):
            if node is None:
                return
            _walk(node.left_child)
            if node.left_child is None and node.right_child is None:
                self.tree_code += f"\n\t{node.node_id}({node.relation.upper()})"
                self.tree_code += f"\n\t{node.node_id}---{node.node_id}_ltxt[{node.left_edus_txt}]"
                self.tree_code += f"\n\t{node.node_id}---{node.node_id}_rtxt[{node.right_edus_txt}]"
            else:
                if node.left_child is not None:
                    self.tree_code += f"\n\t{node.node_id}({node.relation.upper()})---{node.left_child.node_id}"
                else:
                    self.tree_code += f"\n\t{node.node_id}---N{node.node_id}[{node.left_edus_txt}]"
                if node.right_child is not None:
                    self.tree_code += f"\n\t{node.node_id}({node.relation.upper()})---{node.right_child.node_id}"
                else:
                    self.tree_code += f"\n\t{node.node_id}---M{node.node_id}[{node.right_edus_txt}]"
            _walk(node.right_child)

        _walk(self)
        self.tree_code = self.tree_code.replace("[]", "[s]")


class RSTTree:
    def __init__(self):
        self.root = None
        self.inorder_txt = ""
        self.node_stack = []
        self.triforms = {}
        self.biforms = {}
        self.joint_relations = []


# ---------------------------------------------------------------------------
# Tree traversal helpers
# ---------------------------------------------------------------------------

def inorder_traversal(node, rst_tree):
    if node is None:
        return
    inorder_traversal(node.left_child, rst_tree)
    rst_tree.inorder_txt += node.relation + " "
    inorder_traversal(node.right_child, rst_tree)


def inorder_triforms_extract(node, rst_tree):
    """Extract all sibling-based 3-node patterns (left-child, parent, right-child)."""
    if node is None:
        return
    if node.left_child is not None and node.right_child is not None:
        node.generate_tree_code()
        tid = f"{node.left_child.node_id}_{node.node_id}_{node.right_child.node_id}"
        if tid not in rst_tree.triforms:
            rst_tree.triforms[tid] = {
                "text": f"{node.left_child.node_text}   {node.relation.upper()}   {node.right_child.node_text}",
                "triform_type": f"{node.left_child.relation} {node.relation} {node.right_child.relation}",
                "tree_code": node.tree_code,
            }
    inorder_triforms_extract(node.left_child, rst_tree)
    inorder_triforms_extract(node.right_child, rst_tree)


def inorder_triforms2_extract(node, rst_tree):
    """Extract left-grandparent 3-node patterns (for Joint-Joint-Evaluation detection)."""
    if node is None:
        return
    if node.parent is not None and node is node.parent.left_child:
        node.parent.generate_tree_code()
        if node.left_child is not None:
            tid = f"{node.left_child.node_id}_{node.node_id}_{node.parent.node_id}"
            if tid not in rst_tree.triforms:
                rst_tree.triforms[tid] = {
                    "text": f"{node.left_child.node_text}   {node.relation.upper()}   {node.parent.node_text}",
                    "triform_type": f"{node.left_child.relation} {node.relation} {node.parent.relation}",
                    "tree_code": node.parent.tree_code,
                }
        if node.right_child is not None:
            tid = f"{node.right_child.node_id}_{node.node_id}_{node.parent.node_id}"
            if tid not in rst_tree.triforms:
                rst_tree.triforms[tid] = {
                    "text": f"{node.right_child.node_text}   {node.relation.upper()}   {node.parent.node_text}",
                    "triform_type": f"{node.right_child.relation} {node.relation} {node.parent.relation}",
                    "tree_code": node.parent.tree_code,
                }
    inorder_triforms2_extract(node.left_child, rst_tree)
    inorder_triforms2_extract(node.right_child, rst_tree)


def inorder_biforms_extract(node, rst_tree):
    if node is None:
        return
    for child, ctype in [(node.right_child, "right"), (node.left_child, "left")]:
        if child is not None:
            node.generate_tree_code()
            bid = f"{node.node_id}_{child.node_id}"
            rst_tree.biforms.setdefault(bid, {
                "text": node.node_text,
                "triform_type": f"{node.relation} {child.relation}",
                "tree_code": node.tree_code,
            })
    inorder_biforms_extract(node.left_child, rst_tree)
    inorder_biforms_extract(node.right_child, rst_tree)


# ---------------------------------------------------------------------------
# BU parser builder
# ---------------------------------------------------------------------------

def _find_largest_spans(spans, span_scope):
    scope_left, scope_right = span_scope.split("-")
    max_left = max_right = ""
    max_left_size = max_right_size = -1
    for span in spans:
        l, r = span.split("-")
        if l == scope_left:
            size = int(r) - int(l)
            if size > max_left_size:
                max_left_size, max_left = size, span
        if r == scope_right:
            size = int(r) - int(l)
            if size > max_right_size:
                max_right_size, max_right = size, span
    return max_left, max_right


def build_tree_from_budis(parse_string, edus):
    """
    Build an RSTTree from BU parser .dis output.

    Args:
        parse_string: content of a .dis file
        edus: list of EDU strings (one per line from the .edus file)

    Returns:
        (inorder_txt, triforms, full_tree_code)
    """
    bu_nodes = {}
    spans = []
    node_nb = 0

    for tag in parse_string.split("\n")[:-1]:
        span_id = tag.split(",")[0].split("(")[2] + "-" + tag.split(")")[0].split(", ")[1]
        relation = tag.split("'")[3]
        bu_nodes.setdefault(span_id, relation)
        spans.append(span_id)
        if int(span_id.split("-")[0]) > node_nb:
            node_nb = int(span_id.split("-")[0])

    root = None
    node_count = [1]
    node_stack = []

    def _build(spans, span_scope, direction):
        nonlocal root
        if not spans:
            return
        is_left_edu = is_right_edu = False

        left_span, right_span = _find_largest_spans(spans, span_scope)
        relation = bu_nodes[left_span]
        if relation == "span":
            relation = bu_nodes[right_span]

        node = RSTNode("", relation, "", node_count[0], None, None)
        node_stack.append(node)
        node_count[0] += 1

        if left_span.split("-")[0] == left_span.split("-")[1]:
            node_stack[-1].set_left_edu(edus[int(left_span.split("-")[0]) - 1])
            is_left_edu = True
        if right_span.split("-")[0] == right_span.split("-")[1]:
            node_stack[-1].set_right_edu(edus[int(right_span.split("-")[0]) - 1])
            is_right_edu = True

        spans.remove(right_span)
        spans.remove(left_span)

        if root is None:
            root = node
        elif direction == "left":
            node_stack[-2].set_left_child(node)
            node.set_parent(node_stack[-2])
        elif direction == "right":
            node_stack[-2].set_right_child(node)
            node.set_parent(node_stack[-2])

        if not is_left_edu:
            _build(spans, left_span, "left")
            node_stack.pop()
        if not is_right_edu:
            _build(spans, right_span, "right")
            node_stack.pop()

    _build(spans, f"1-{node_nb}", None)
    root.generate_tree_code()

    rst_tree = RSTTree()
    inorder_triforms_extract(root, rst_tree)
    inorder_triforms2_extract(root, rst_tree)

    return rst_tree.inorder_txt, rst_tree.triforms, root.tree_code


# ---------------------------------------------------------------------------
# DMRST (top-down) parser builder
# ---------------------------------------------------------------------------

def _get_edu_text(tokens, segments):
    edus_text = []
    for i, index in enumerate(segments):
        if i + 1 == len(segments):
            break
        if index == 0:
            sent = "".join(tokens[index:segments[i + 1] + 1])
        else:
            sent = "".join(tokens[index + 1:segments[i + 1] + 1])
        sent = " ".join(token.replace(" ", "") for token in sent.split("▁"))
        edus_text.append(sent.replace("▁", " ")[1:])
    return edus_text


def build_tree_from_constituency(parse_string, tokens, segments):
    """
    Build an RSTTree from DMRST constituency string output.

    Args:
        parse_string: constituency string from DMRST
        tokens: list of sub-word tokens
        segments: list of segment boundary indices

    Returns:
        (inorder_txt, triforms, full_tree_code)
    """
    constituents = parse_string.split(") (")
    constituents[0] = constituents[0][1:]
    constituents[-1] = constituents[-1][:-1]

    segments = [0] + segments
    relations_spans = {}
    node_id = 0

    for constituent in constituents:
        parts = constituent.split(":")
        if parts[0] == "ON":
            continue

        leftedu = parts[0]
        leftedu_end = parts[2].split(",")[0]
        rightedu_begin = parts[2].split(",")[1]
        rightedu = parts[4]
        relation = parts[1].split("=")[1]
        if relation == "span":
            relation = parts[3].split("=")[1]

        li, le, rb, ri = int(leftedu), int(leftedu_end), int(rightedu_begin), int(rightedu)
        if li == le:
            li -= 1
        if ri == rb:
            rb -= 1

        edus_txt = _get_edu_text(tokens, segments)
        left_edus_txt = " ".join(edus_txt[li:le])
        right_edus_txt = " ".join(edus_txt[rb:ri])

        node_text = "".join(f"[{e}]" for e in edus_txt[li:le])
        node_text += relation.upper()
        node_text += "".join(f"[{e}]" for e in edus_txt[rb:ri])
        node_text += f"{li}_{le}_{rb}_{ri}_{edus_txt}"

        key = f"{leftedu}-{rightedu}"
        relations_spans[key] = {
            "sum": ri - li,
            "node": RSTNode(key, relation, node_text, node_id, left_edus_txt, right_edus_txt),
        }
        node_id += 1

    root = None
    leftparents = []
    rightparents = []

    for rspan, rdata in relations_spans.items():
        node = rdata["node"]
        node_sum = rdata["sum"]
        leftedu, rightedu = rspan.split("-")

        if all(node_sum >= relations_spans[s]["sum"] for s in relations_spans):
            root = node
            continue

        parent = None
        is_left = None
        min_sum = 0

        for jspan, jdata in relations_spans.items():
            if jspan == rspan or jspan in leftparents:
                continue
            if node_sum > jdata["sum"]:
                continue
            if leftedu == jspan.split("-")[0] and min_sum < jdata["sum"]:
                min_sum = jdata["sum"]
                parent = jdata["node"]
                is_left = True
                leftparents.append(jspan)

        if not is_left:
            min_sum = 9_999_999_999
            for jspan, jdata in relations_spans.items():
                if jspan == rspan or jspan in rightparents:
                    continue
                if node_sum > jdata["sum"]:
                    continue
                if rightedu == jspan.split("-")[1] and min_sum > jdata["sum"]:
                    min_sum = jdata["sum"]
                    parent = jdata["node"]
                    is_left = False
                    rightparents.append(jspan)

        if parent is not None:
            if is_left:
                parent.set_left_child(node)
            else:
                parent.set_right_child(node)
            node.set_parent(parent)

    root.generate_tree_code()
    rst_tree = RSTTree()
    inorder_triforms_extract(root, rst_tree)
    inorder_triforms2_extract(root, rst_tree)

    return rst_tree.inorder_txt, rst_tree.triforms, root.tree_code

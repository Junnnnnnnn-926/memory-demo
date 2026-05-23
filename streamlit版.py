import streamlit as st
import tempfile
import os
from graphviz import Digraph

# ========== 页面配置 ==========
st.set_page_config(page_title="C vs Python 内存对比", layout="wide")

# ========== 初始化 session_state ==========
if "scene" not in st.session_state:
    st.session_state.scene = None
if "c_step" not in st.session_state:
    st.session_state.c_step = 0
if "py_step" not in st.session_state:
    st.session_state.py_step = 0
if "show_app" not in st.session_state:
    st.session_state.show_app = False

# ========== C语言内存描述 ==========
def get_c_memory_text(scene, step):
    configs = {
        ("varAssign", 1): "步骤1: int a = 10\n\n| 变量 | 地址 | 值 |\n|------|------|-----|\n| a | 0x7FFD0000 | 10 |",
        ("varAssign", 2): "步骤2: int b = a\n\n| 变量 | 地址 | 值 |\n|------|------|-----|\n| a | 0x7FFD0000 | 10 |\n| b | 0x7FFD0004 | 10 |",
        ("varAssign", 3): "步骤3: a = 20\n\n| 变量 | 地址 | 值 |\n|------|------|-----|\n| a | 0x7FFD0000 | 20 |\n| b | 0x7FFD0004 | 10 |",
        
        ("oneList", 1): "步骤1: int arr[3] = {10, 20, 30}\n\n| 地址 | arr[0] | arr[1] | arr[2] |\n|------|--------|--------|--------|\n| 0x7FFD1000 | 10 | 20 | 30 |",
        ("oneList", 2): "步骤2: int *p = arr\n\n| 变量 | 地址 | 指向 |\n|------|------|------|\n| arr | 0x7FFD1000 | 数组首地址 |\n| p | 0x7FFD100C | 0x7FFD1000 |",
        ("oneList", 3): "步骤3: arr[0] = 99\n\n| 地址 | arr[0] | arr[1] | arr[2] |\n|------|--------|--------|--------|\n| 0x7FFD1000 | 99 | 20 | 30 |\n\np 仍指向同一地址",
        
        ("twoList", 1): "步骤1: int mat[2][2] = {{1,2},{3,4}}\n\n| 地址 | mat[0][0] | mat[0][1] | mat[1][0] | mat[1][1] |\n|------|-----------|-----------|-----------|-----------|\n| 0x7FFD2000 | 1 | 2 | 3 | 4 |\n\n连续内存，行优先存储",
        
        ("copyMode", 1): "步骤1: int original = 100\n\n| 变量 | 地址 | 值 |\n|------|------|-----|\n| original | 0x7FFD3000 | 100 |",
        ("copyMode", 2): "步骤2: int ref = original\n\n| 变量 | 地址 | 值 |\n|------|------|-----|\n| original | 0x7FFD3000 | 100 |\n| ref | 0x7FFD3004 | 100 |\n\n独立内存空间，各自独立",
    }
    return configs.get((scene, step), "点击分步执行开始演示")

# ========== Python各步骤状态 ==========
class MemoryState:
    pass

def get_python_state(scene, step):
    if scene == "varAssign":
        if step == 0:
            return {}
        elif step == 1:
            state = MemoryState()
            state.a = 10
            return vars(state)
        elif step == 2:
            state = MemoryState()
            state.a = 10
            state.b = 10
            return vars(state)
        elif step >= 3:
            state = MemoryState()
            state.a = 20
            state.b = 10
            return vars(state)
    
    elif scene == "oneList":
        if step == 0:
            return {}
        elif step == 1:
            state = MemoryState()
            state.arr = [10, 20, 30]
            return vars(state)
        elif step == 2:
            state = MemoryState()
            state.arr = [10, 20, 30]
            state.p = state.arr
            return vars(state)
        elif step >= 3:
            state = MemoryState()
            state.arr = [99, 20, 30]
            state.p = state.arr
            return vars(state)
    
    elif scene == "twoList":
        if step == 0:
            return {}
        elif step >= 1:
            state = MemoryState()
            state.mat = [[1, 2], [3, 4]]
            return vars(state)
    
    elif scene == "copyMode":
        import copy
        if step == 0:
            return {}
        elif step == 1:
            state = MemoryState()
            state.original = [[1, 2], [3, 4]]
            return vars(state)
        elif step == 2:
            state = MemoryState()
            state.original = [[1, 2], [3, 4]]
            state.ref = state.original
            return vars(state)
        elif step == 3:
            state = MemoryState()
            state.original = [[1, 2], [3, 4]]
            state.ref = state.original
            state.shallow = state.original.copy()
            return vars(state)
        elif step == 4:
            state = MemoryState()
            state.original = [[1, 2], [3, 4]]
            state.ref = state.original
            state.shallow = state.original.copy()
            state.deep = copy.deepcopy(state.original)
            return vars(state)
        elif step >= 5:
            state = MemoryState()
            state.original = [[99, 2], [3, 4]]
            state.ref = state.original
            state.shallow = [[99, 2], [3, 4]]
            state.deep = copy.deepcopy([[1, 2], [3, 4]])
            return vars(state)
    
    return {}

# ========== 场景配置 ==========
code_config = {
    "varAssign": {
        "c": "int a = 10;\nint b = a;\na = 20;",
        "py": "a = 10\nb = a\na = 20",
        "c_step_num": 3,
        "py_step_num": 3
    },
    "oneList": {
        "c": "int arr[3] = {10, 20, 30};\nint *p = arr;\narr[0] = 99;",
        "py": "arr = [10, 20, 30]\np = arr\narr[0] = 99",
        "c_step_num": 3,
        "py_step_num": 3
    },
    "twoList": {
        "c": "int mat[2][2] = {{1, 2}, {3, 4}};",
        "py": "mat = [[1, 2], [3, 4]]",
        "c_step_num": 1,
        "py_step_num": 2
    },
    "copyMode": {
        "c": "int original = 100;\nint ref = original;",
        "py": "import copy\noriginal = [[1,2],[3,4]]\nref = original\nshallow = original.copy()\ndeep = copy.deepcopy(original)",
        "c_step_num": 2,
        "py_step_num": 5
    }
}

# ========== 欢迎页面 ==========
if not st.session_state.show_app:
    st.markdown("""
        <style>
        .intro-card {
            text-align: center;
            background: white;
            padding: 60px 80px;
            border-radius: 30px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
            border: 2px solid #887ad0;
            max-width: 600px;
            margin: 100px auto;
        }
        .intro-title {
            font-size: 48px;
            background: linear-gradient(135deg, #eaa6d5, #cd87e9);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
        }
        </style>
        <div class="intro-card">
            <div class="intro-title">C与Python内存变化可视化对比</div>
            <br><br>
        </div>
    """, unsafe_allow_html=True)
    
    if st.button("进入可视化系统", key="enter_btn", use_container_width=True):
        st.session_state.show_app = True
        st.rerun()
    st.stop()

# ========== 主应用界面 ==========
st.markdown("""
<style>
.c-panel { background: #f9dcdc; border-radius: 15px; padding: 15px; border: 2px solid #c9def7; }
.python-panel { background: #bcd3f5; border-radius: 15px; padding: 15px; border: 2px solid #887ad0; }
</style>
""", unsafe_allow_html=True)

col1, col2, col3 = st.columns([1, 3, 1])
with col1:
    if st.button("返回", key="back_btn"):
        st.session_state.show_app = False
        st.session_state.scene = None
        st.rerun()
with col2:
    st.title("C语言 vs Python 内存模型对比")
with col3:
    st.write("")
st.caption("C: 直接操作内存地址存数据 | Python: 全是引用指针，只存地址不存本体")

# ========== 场景选择 ==========
if st.session_state.scene is None:
    st.markdown("### 请选择演示场景")
    col_a, col_b, col_c, col_d = st.columns(4)
    with col_a:
        if st.button("变量赋值", use_container_width=True):
            st.session_state.scene = "varAssign"
            st.session_state.c_step = 0
            st.session_state.py_step = 0
            st.rerun()
    with col_b:
        if st.button("一维列表", use_container_width=True):
            st.session_state.scene = "oneList"
            st.session_state.c_step = 0
            st.session_state.py_step = 0
            st.rerun()
    with col_c:
        if st.button("二维列表", use_container_width=True):
            st.session_state.scene = "twoList"
            st.session_state.c_step = 0
            st.session_state.py_step = 0
            st.rerun()
    with col_d:
        if st.button("拷贝对比", use_container_width=True):
            st.session_state.scene = "copyMode"
            st.session_state.c_step = 0
            st.session_state.py_step = 0
            st.rerun()
    
    st.markdown("---")
    st.markdown("""
    ### 核心区别
    - **C语言**：变量就是内存本身。执行 `int b = a;` 会开辟新的内存空间，把 a 的值复制到 b 的空间中。a 和 b 有各自独立的地址，修改 a 不会影响 b。
    - **Python**：变量是指向对象的引用。执行 `b = a` 让 b 指向 a 所指向的同一个对象，不会创建新对象。修改可变对象的内容会影响所有引用。
    - **本质差异**：C 是 "值语义"（变量存值），Python 是 "引用语义"（变量存地址）。
    """)
    st.stop()

# ========== 已选择场景（修正点：先判断 scene 是否为 None） ==========
if st.session_state.scene is None:
    st.stop()

scene = st.session_state.scene
cfg = code_config[scene]

col_c_btn, col_py_btn, col_reset, col_sync = st.columns(4)

with col_c_btn:
    if st.button("C: 分步执行", use_container_width=True):
        if st.session_state.c_step < cfg["c_step_num"]:
            st.session_state.c_step += 1
with col_py_btn:
    if st.button("Python: 分步执行", use_container_width=True):
        if st.session_state.py_step < cfg["py_step_num"]:
            st.session_state.py_step += 1
with col_reset:
    if st.button("全局重置", use_container_width=True):
        st.session_state.c_step = 0
        st.session_state.py_step = 0
with col_sync:
    if st.button("同步对比播放", use_container_width=True):
        max_steps = max(cfg["c_step_num"], cfg["py_step_num"])
        for i in range(1, max_steps + 1):
            if i <= cfg["c_step_num"]:
                st.session_state.c_step = i
            if i <= cfg["py_step_num"]:
                st.session_state.py_step = i

# ========== 双栏对比 ==========
left, right = st.columns(2)

with left:
    with st.container():
        st.markdown('<div class="c-panel">', unsafe_allow_html=True)
        st.markdown("### C 语言内存模型")
        st.caption("变量直接占用内存空间，存储实际的值")
        
        st.markdown("**C 代码示例**")
        st.code(cfg["c"], language="c")
        
        st.markdown("**内存动态演示**")
        if st.session_state.c_step == 0:
            st.info("点击「C: 分步执行」开始演示")
        else:
            mem_text = get_c_memory_text(scene, st.session_state.c_step)
            st.markdown(mem_text)
        
        st.info("C语言特点：1.每个变量有独立的内存地址 2.赋值操作会复制值到新内存空间 3.修改变量不影响其他变量")
        st.markdown('</div>', unsafe_allow_html=True)

with right:
    with st.container():
        st.markdown('<div class="python-panel">', unsafe_allow_html=True)
        st.markdown("### Python 内存模型")
        st.caption("变量存储引用，指向堆中的对象")
        
        st.markdown("**Python 代码示例**")
        st.code(cfg["py"], language="python")
        
        st.markdown("**内存动态演示**")
        if st.session_state.py_step == 0:
            st.info("点击「Python: 分步执行」开始演示")
        else:
            py_state = get_python_state(scene, st.session_state.py_step)
            if py_state:
                st.markdown(f"**步骤 {st.session_state.py_step}/{cfg['py_step_num']}**")
                
                # 变量表格
                var_data = []
                for name, value in py_state.items():
                    var_data.append({
                        "变量": name,
                        "值": repr(value),
                        "类型": type(value).__name__,
                        "对象ID": hex(id(value))
                    })
                st.dataframe(var_data, use_container_width=True)
                
                # 引用关系图
                try:
                    dot = Digraph()
                    dot.attr(rankdir='TB')
                    
                    with dot.subgraph(name='cluster_stack') as stack:
                        stack.attr(label='栈区 (变量引用)', style='filled', color='lightblue')
                        for name, value in py_state.items():
                            obj_id = hex(id(value))
                            stack.node(f'var_{name}', name, shape='box', style='filled', fillcolor='lightyellow')
                            stack.node(f'obj_{obj_id}', f'对象{obj_id}\n{type(value).__name__}', shape='ellipse', style='filled', fillcolor='lightgreen')
                            stack.edge(f'var_{name}', f'obj_{obj_id}')
                    
                    with dot.subgraph(name='cluster_heap') as heap:
                        heap.attr(label='堆区 (实际对象)', style='filled', color='lightpink')
                        for name, value in py_state.items():
                            obj_id = hex(id(value))
                            if isinstance(value, list):
                                content = f"[{', '.join(str(x) for x in value)}]"
                                heap.node(f'content_{obj_id}', f'内容: {content}', shape='note', style='filled', fillcolor='white')
                                dot.edge(f'obj_{obj_id}', f'content_{obj_id}')
                    
                    st.graphviz_chart(dot)
                except Exception as e:
                    st.warning(f"绘图失败: {e}")
                    
        st.success("Python特点：1.变量存储对象的引用（地址）2.赋值操作复制引用，不创建新对象 3.多个变量可指向同一对象")
        st.markdown('</div>', unsafe_allow_html=True)

# 进度条
st.markdown("---")
col_prog1, col_prog2 = st.columns(2)
with col_prog1:
    st.progress(st.session_state.c_step / cfg["c_step_num"] if cfg["c_step_num"] > 0 else 1,
                text=f"C 语言进度: {st.session_state.c_step}/{cfg['c_step_num']}")
with col_prog2:
    st.progress(st.session_state.py_step / cfg["py_step_num"] if cfg["py_step_num"] > 0 else 1,
                text=f"Python 进度: {st.session_state.py_step}/{cfg['py_step_num']}")
# PixelMind AI — 개발 문서 (Development Specification)

> **프로젝트명**: PixelMind AI (가칭)  
> **목표**: AI가 픽셀 아트를 이해·설계·드로잉·평가·개선하는 자율형 도트 아티스트 시스템 구축  
> **1차 개발 범위 (MVP)**: **P0 (Pixel Engine) → P1 (AI Drawing Agent) → P2 (Pixel Reviewer)**

---

## 1. 프로젝트 개요 및 핵심 원칙

### 1.1 핵심 비전
단순히 사람이 그리는 도트 툴이나 기존 이미지 생성 모델의 래퍼(Wrapper)가 아니라, **AI가 픽셀 단위의 구조와 문법(Pixel Grammar)을 이해하고 결정론적 엔진 위에서 자율적으로 그림을 완성·검수·수정하는 시스템**을 구축한다.

### 1.2 설계 대원칙
1. **해상도 유연성**: `32×32`는 기본 작업 해상도일 뿐, 표현의 한계가 아니다. (`16×16`, `32×32`, `64×64`, `128×128` 등 확장 가능 구조)
2. **결정론적 실행 분리**: AI는 "무엇을 그릴지(명령)"를 결정하고, **Pixel Drawing Engine**이 "실제 픽셀 연산"을 결정론적으로 실행한다.
3. **데이터 3종 저장 원칙**: 완성된 PNG만 저장하지 않고 반드시 아래 3가지를 함께 저장한다.
   - **최종 PNG** (렌더링 결과물)
   - **Pixel Document** (캔버스, 레이어, 팔레트, 프레임, 픽셀 데이터)
   - **Action History** (AI가 실행한 명령 시퀀스 및 Undo/Redo 이력)
4. **선(先) 작동 시스템, 후(後) 지능 고도화**: 자체 모델 학습 전에 기존 LLM(OpenAI-compatible API) + 결정론적 엔진 + 독립 평가 시스템으로 P0~P2를 먼저 완성하고 실패 원인을 계량화한다.

---

## 2. 시스템 아키텍처

### 2.1 7-엔진 파이프라인 구조

```text
[자연어 프롬프트]
       │
       ▼
1. Prompt Understanding Engine  ──▶ 구조화된 작업 요구사항 (Spec)
       │
       ▼
2. Pixel Planning Engine        ──▶ 구도·실루엣·팔레트·레이어·단계별 계획
       │
       ▼
3. Pixel Drawing Engine         ◀──┐ (결정론적 픽셀 명령 실행 & 이력 관리)
       │                           │
       ▼                           │
4. Pixel Renderer               │ (Canvas 2D / 확대 관찰용 이미지 생성)
       │                           │
       ▼                           │
5. Pixel Critic Engine          │ (형태·색상·외곽선·오류 평가)
       │                           │
       ├── [수정 필요] ────────────┘
       ▼
6. Pixel Refinement Engine      ──▶ 문제 영역만 선택적 부분 수정
       │
       ▼
7. Pixel Evaluation Engine      ──▶ PQS 점수 기록 · 전략 성과 비교 (P4+)
```

### 2.2 기술 스택

| 영역 | 기술 | 비고 |
|---|---|---|
| **Frontend UI** | React + TypeScript | 캔버스 뷰어, 레이어/팔레트 패널, Action History 타임라인 |
| **Renderer** | HTML5 Canvas 2D | `imageSmoothingEnabled = false`, 확대/그리드 오버레이 지원 |
| **Drawing Engine** | TypeScript | 프론트엔드와 명령 스키마 공유, 결정론적 버퍼 연산 |
| **Image Processing** | Python + Pillow + NumPy | 픽셀 분석, 규칙 기반 오류 검사(Pixel Craft), PNG/GIF 내보내기 |
| **AI Orchestration** | Python | 7개 엔진 파이프라인, 에이전트 루프, Critic/Refinement 제어 |
| **Model Interface** | OpenAI-compatible API | 모델 독립형(Model-agnostic) 인터페이스 |
| **Storage** | SQLite (초기) → PostgreSQL | Pixel Document, Action History, 평가 로그 저장 |
| **Export** | PNG, GIF, JSON, Aseprite | 게임 엔진 및 외부 툴 연동 |

---

## 3. 권장 디렉토리 구조

```text
pixelmindai/
├── docs/
│   └── DEVELOPMENT_SPEC.md       # 본 개발 문서
├── packages/
│   └── pixel-engine/             # [TS] P0: 결정론적 픽셀 엔진 (공유 코어)
│       ├── src/
│       │   ├── types.ts          # Canvas, Layer, Palette, Command 타입
│       │   ├── buffer.ts         # 정수 좌표 RGBA 픽셀 버퍼 연산
│       │   ├── commands.ts       # 계층형 명령어 실행기 & Undo/Redo
│       │   ├── layers.ts         # 레이어 합성 및 가시성 관리
│       │   └── export.ts         # JSON / Raw RGBA 내보내기
│       └── tests/
├── apps/
│   └── web/                      # [React + TS] 캔버스 UI & 디버거
│       ├── src/
│       │   ├── components/       # Canvas2D 뷰어, 레이어/팔레트, 히스토리 뷰
│       │   └── App.tsx
│       └── package.json
├── services/
│   └── ai-orchestrator/          # [Python] P1~P2: 에이전트 & 평가 엔진
│       ├── app/
│       │   ├── engines/
│       │   │   ├── understanding.py
│       │   │   ├── planning.py
│       │   │   ├── critic.py
│       │   │   ├── refinement.py
│       │   │   └── evaluation.py
│       │   ├── llm/              # OpenAI-compatible 클라이언트
│       │   ├── analysis/         # Pillow/NumPy 기반 Pixel Craft 검사기
│       │   └── storage/          # SQLite 모델 및 리포지토리
│       └── tests/
└── README.md
```

---

## 4. 핵심 데이터 모델 및 명령 스키마 (P0)

### 4.1 Pixel Document 스키마
- **좌표계**: 정수 좌표 `(x, y)`만 허용 (`0 <= x < width`, `0 <= y < height`)
- **색상**: RGBA Hex (`#RRGGBBAA` 또는 `#RRGGBB`, 투명 `#00000000`)
- **안티앨리어싱**: 전면 금지

```json
{
  "version": "1.0",
  "id": "doc_20261202_001",
  "width": 32,
  "height": 32,
  "background": "transparent",
  "palette": ["#00000000", "#1A1C2C", "#C87942", "#F4B41B"],
  "layers": [
    {
      "id": "layer_silhouette",
      "name": "Base Silhouette",
      "visible": true,
      "opacity": 1.0,
      "pixels": {}
    }
  ],
  "activeLayerId": "layer_silhouette"
}
```

### 4.2 기본 레이어 프리셋
그림의 종류(캐릭터, 아이템, 풍경 등)에 따라 자동 구성하되, 기본 7개 레이어를 지원한다.
1. `Background`
2. `Base Silhouette`
3. `Main Body`
4. `Details`
5. `Shadow`
6. `Highlight`
7. `Outline`

### 4.3 계층형 픽셀 명령 (Hierarchical Commands)
AI는 작업 맥락에 맞는 추상화 수준을 선택하며, **모든 명령은 엔진 내부에서 픽셀 단위 결정론적 연산으로 분해**되어 Action History에 기록된다.

| 명령 계층 | Action 예시 | 설명 |
|---|---|---|
| **Pixel** | `set_pixel`, `erase_pixel` | 단일 좌표 `(x, y)` 색상 변경 |
| **Stroke** | `draw_line`, `draw_stroke` | Bresenham 직선 및 연결된 픽셀 경로 |
| **Shape** | `draw_rect`, `draw_circle`, `draw_polygon` | 정수 좌표 기반 도형(채우기/외곽선) |
| **Region** | `draw_region`, `flood_fill` | 사각 영역 채우기 및 인접 영역 채우기 |
| **Structure** | `draw_structure` | 머리, 몸통, 다리 등 의미 단위 그룹 |
| **Scene** | `compose_scene` | 캐릭터와 배경 레이어 전체 구성 |

**명령 JSON 예시:**
```json
{
  "commandId": "cmd_0042",
  "timestamp": "2026-12-02T12:24:00Z",
  "layer": "Main Body",
  "action": "draw_region",
  "params": {
    "x": 8,
    "y": 12,
    "width": 16,
    "height": 12,
    "color": "#C87942"
  }
}
```

---

## 5. 단계별 개발 로드맵 및 완료 기준 (P0 ~ P2)

### Phase 0 (P0): Pixel Engine — 최우선
- **목표**: AI 없이도 독립적으로 안정 작동하는 결정론적 픽셀 엔진 및 뷰어 구축
- **구현 항목**:
  - `32×32` 기본 캔버스 생성 및 가변 해상도(`16×16` ~ `128×128`) 지원
  - 계층형 명령(`Pixel`, `Stroke`, `Shape`, `Region`)의 결정론적 실행기
  - 레이어 추가/삭제/가시성/합성 엔진
  - 팔레트 관리 및 색상 제약 검증
  - Action History 기반 `Undo / Redo` 및 스냅샷 복원
  - `PNG`, `JSON(Pixel Document + Action History)` 내보내기
- **완료 기준 (DoD)**:
  - 동일 명령 시퀀스 실행 시 100% 동일한 픽셀 버퍼 및 PNG 해시 생성
  - 단위 테스트(경계값, 투명도, Undo/Redo 일관성) 통과

### Phase 1 (P1): AI Drawing Agent
- **목표**: 자연어 입력을 받아 사람 개입 없이 `32×32` 도트 아트를 처음부터 끝까지 자율 완성
- **구현 항목**:
  - **Prompt Understanding Engine**: 자연어 → 대상, 스타일, 해상도, 팔레트 제약 구조화
  - **Pixel Planning Engine**: 형태 우선 사고(Shape-first Reasoning: 실루엣 → 기본 형태 → 세부 묘사) 기반 작업 계획 수립
  - **Tool/Command Loop**: LLM이 픽셀 명령을 생성하고 Pixel Engine에 실행 요청
  - **Renderer 연동**: 현재 캔버스 상태를 확대(예: 8x/16x + 그리드) 렌더링하여 에이전트에게 시각적 피드백 제공
- **완료 기준 (DoD)**:
  - 예: `"32x32 주황색 고양이"` 입력 시 에러 없이 유효한 PNG + Pixel Document + Action History 자동 생성

### Phase 2 (P2): Pixel Reviewer
- **목표**: AI가 자신의 결과물을 관찰하고, 구조적·픽셀 문법적 결함을 발견해 해당 영역만 선택적으로 수정
- **구현 항목**:
  - **Pixel Critic Engine**:
    - 시각적 관찰(Vision LLM): 의도한 대상과 일치하는지(Semantic), 비율/실루엣이 자연스러운지(Structural) 평가
    - 규칙 기반 검사(Python/NumPy): 고립 픽셀(Isolated pixels), 계단 현상(Jaggies), 부자연스러운 밴딩(Banding) 탐지
  - **Pixel Refinement Engine**:
    - 수정 대상 영역(Bounding Box / Layer)만 타겟팅하여 명령 생성
    - **변경되지 않은 영역의 픽셀 동일성 검증** (회귀 오류 방지)
- **완료 기준 (DoD)**:
  - Critic이 최소 1개 이상의 결함을 탐지하고, Refinement 후 비대상 영역을 훼손하지 않으면서 결함이 개선됨을 입증

---

## 6. 자체 평가 시스템 (PQS) 및 벤치마크 (P3~P4 대비)

단일 AI의 주관적 자기 평가를 배제하기 위해 4가지 독립 축으로 평가한다.

### 6.1 Pixel Quality Score (PQS) 초기 가중치
| 평가 항목 | 비중 | 측정 방식 |
|---|---|---|
| **의미 전달 (Semantic)** | 30% | 별도 Vision 모델 / 블라인드 평가 |
| **형태 구성 (Structural)** | 25% | 실루엣 식별성, 비율, 형태 분석 |
| **픽셀 표현 (Pixel Craft)** | 25% | 규칙 기반 검사 (클러스터, 밴딩, 계단 현상, 팔레트) |
| **색상 조화 (Color Harmony)** | 10% | 팔레트 램프(Ramp) 및 대비 분석 |
| **요구사항 준수 (Compliance)** | 10% | 해상도, 레이어, 부분 수정 보존율(Consistency) |

> **참고**: 위 가중치는 초기 가설이며, 추후 인간 평가와의 상관관계 측정을 통해 보정한다.

### 6.2 Pixel Benchmark (최소 100개 과제)
- **구성**: 동물(20), 사람·캐릭터(20), 음식·생활용품(15), 무기·아이템(15), 건물·자연(15), 배경·풍경(10), 추상·기하학(5)
- **원칙**: 벤치마크 세트는 전략 최적화/학습 데이터와 엄격히 분리하여 일반화 성능을 측정한다.

---

## 7. 다음 실행 액션 (Immediate Next Steps)
1. `packages/pixel-engine` TypeScript 프로젝트 초기화 및 `types.ts`, `buffer.ts` 구현 (**P0 시작**)
2. `apps/web` React + Canvas 2D 뷰어 연결하여 P0 엔진 시각적 검증
3. `services/ai-orchestrator` Python 환경 구성 및 OpenAI-compatible LLM 연동 (**P1 준비**)

---

## 8. Phase 6 (P6): Production & Benchmark Studio

- **목표**: 100개 과제 벤치마크 자동화, 모델 블라인드 비교, 웹-백엔드 API 연동 및 게임 에셋 파이프라인 완성
- **구현 항목**:
  - **100-Task Pixel Benchmark Runner**: 분류별 100개 과제를 자동 실행하고 최초 품질, 수정 후 품질, 회귀 오류율, 토큰 비용, 소요 시간 집계
  - **Model-Agnostic A/B Arena**: OpenAI-compatible API 기반 다중 모델 블라인드 평가 및 PQS 상관관계 보정
  - **Web-Orchestrator API Bridge**: `apps/web`에서 `services/ai-orchestrator`를 직접 호출해 실시간 드로잉 과정 및 Critic 수정 내역 시각화
  - **Extended Asset Export**: GIF 애니메이션 및 Aseprite(`.aseprite`) 포맷 내보내기 지원
- **완료 기준 (DoD)**:
  - 100개 벤치마크 전수 실행 리포트 생성 및 웹 UI에서 프롬프트 입력 → 자율 드로잉 → 검수/수정 → 에셋 다운로드 전 과정 동작

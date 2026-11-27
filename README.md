# 식품표시 검토 Agent

배합기준서를 기준으로 포장재 표시문안과 디자인 파일이 식품 표시 기준에 맞는지 검토하는 품질안전팀 실습용 Agent.

## 구성
| 경로 | 내용 |
|---|---|
| `.claude/skills/label-review/SKILL.md` | Claude Code 스킬: 검토 절차, 법령 MCP 조회, 판정 등급(위반/주의/확인필요) |
| `scripts/check_formulation.py` | 1단계: 배합기준서(PDF) 배합비 합계 검증, `_검토.pdf` 사본에 표시 |
| `tests/make_sample.py` | 가상 샘플 배합기준서 PDF 생성 (실제 데이터 아님) |

## 사용
```bash
pip install pymupdf reportlab
python3 tests/make_sample.py /tmp
python3 scripts/check_formulation.py /tmp/sample_bad.pdf
```

## 원칙
- 실제 회사 데이터(배합비, 주소, 품목보고번호 등)와 검토 결과 파일은 저장소에 올리지 않는다 (`.gitignore`).
- API 키는 코드·문서에 쓰지 않는다.
- Agent는 검토 보조 도구이며, 최종 표시 적합성 판단과 결재 책임은 품질팀에 있다.

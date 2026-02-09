from typing import Dict, List, Any




class SearchEvaluator:

    def __init__(self, qdrant_manager):
        self.qdrant_manager = qdrant_manager

    def _calculate_core_metrics(self, a: int, b: int, c: int) -> Dict[str, float]:
        recall: float | None
        if (a + c) == 0:
            recall = None
        else:
            recall = a / (a + c)

        precision: float
        if (a + b) == 0:
            precision = 0.0
        else:
            precision = a / (a + b)

        f_measure: float = 0.0
        if precision > 0 and recall is not None and recall > 0:
            f_measure = 2.0 * precision * recall / (precision + recall)

        return {
            "TP_FoundRelevant_a": float(a),
            "FP_FoundIrrelevant_b": float(b),
            "FN_NotFoundRelevant_c": float(c),
            "Recall": recall if recall is not None else -1.0,
            "Precision": precision,
            "F1_Measure": f_measure,
        }

    def evaluate_query(self, query: str, relevant_doc_ids: List[str], limit: int = 10, score_threshold: float = 0.3) -> Dict[str, Any]:
        search_results = self.qdrant_manager.search(query=query, limit=limit, score_threshold=score_threshold)
        found_doc_ids = {result['document_id'] for result in search_results}

        relevant_set = set(relevant_doc_ids)

        a = len(found_doc_ids.intersection(relevant_set))
        b = len(found_doc_ids.difference(relevant_set))
        c = len(relevant_set.difference(found_doc_ids))

        metrics = self._calculate_core_metrics(a, b, c)

        return {
            "query": query,
            "ground_truth_total": len(relevant_doc_ids),
            "search_limit": limit,
            "found_total": len(found_doc_ids),
            "relevant_found_ids": list(found_doc_ids.intersection(relevant_set)),
            "irrelevant_found_ids": list(found_doc_ids.difference(relevant_set)),
            **metrics
        }

    def evaluate_multiple_queries(self, evaluations: List[Dict[str, Any]], method: str = "micro") -> Dict[str, float]:
        valid_evals = [e for e in evaluations if e['ground_truth_total'] > 0]

        if not valid_evals:
            return {"Note": -1.0, "Micro_Recall": 0.0, "Micro_Precision": 0.0, "Micro_F1_Measure": 0.0}

        if method == "micro":
            total_a = sum(int(e['TP_FoundRelevant_a']) for e in valid_evals)
            total_b = sum(int(e['FP_FoundIrrelevant_b']) for e in valid_evals)
            total_c = sum(int(e['FN_NotFoundRelevant_c']) for e in valid_evals)

            micro_metrics = self._calculate_core_metrics(total_a, total_b, total_c)
            return {f"Micro_{k}": v for k, v in micro_metrics.items()}

        elif method == "macro":
            valid_recall_evals = [e for e in valid_evals if e['Recall'] != -1.0]

            total_recall = sum(e['Recall'] for e in valid_recall_evals)
            total_precision = sum(e['Precision'] for e in valid_evals)

            macro_recall = total_recall / len(valid_recall_evals) if valid_recall_evals else 0.0
            macro_precision = total_precision / len(valid_evals)

            macro_f_measure = 0.0
            if macro_precision > 0 and macro_recall > 0:
                macro_f_measure = 2.0 * macro_precision * macro_recall / (macro_precision + macro_recall)

            return {
                "Macro_Recall": macro_recall,
                "Macro_Precision": macro_precision,
                "Macro_F1_Measure": macro_f_measure,
            }
        else:
            raise ValueError("Method must be 'micro' or 'macro'")

    def calculate(self) -> Dict[str, float]:
        doc_id_map = {
            "D21": "d2275fde-5a17-470a-9863-b948f20cecb9",
            "D8": "4f762d6a-69df-4864-aca5-c6fa0af569a1",
            "D16": "a5d26ace-4576-4990-9944-cfdbe9a16bc8",
            "D2": "1eb61757-e936-4e74-80aa-41635a651476",
            "D10": "661c1cb1-5910-4b67-8e8d-f293ea5052a0",
            "D9": "50d36aac-99ae-4be1-aae5-6ae2979142e9",
            "D22": "d5691b30-b3b1-47f8-b659-c0a77fac6a9f",
            "D13": "7f0bbe0c-db2c-46e9-b225-3f57d81f3176",
            "D15": "937a2335-ee1c-4bd4-8c69-dae8a9a7359b",
            "D19": "c5e2ea15-1c47-4cc5-9378-4bf86f8c15e0",
            "D4": "34a46884-19a1-4d65-a166-3e58cabc841f",
            "D14": "87c2c177-7036-4db8-8468-099b9f9e4fe9",
        }

        test_queries = [
            ("Italian pizza recipes and cooking", [doc_id_map[id] for id in ["D21", "D8", "D16", "D2", "D10", "D9"]], 6),
            ("Classics in Russian literature", [doc_id_map[id] for id in ["D22", "D13"]], 5),
            ("Beaches and cruises", [doc_id_map[id] for id in ["D15", "D19"]], 5),
            ("Popular team sports", [doc_id_map[id] for id in ["D4", "D14"]], 5)
        ]

        all_evaluations = []

        for query, relevant_ids, limit in test_queries:
            evaluation_result = self.evaluate_query(query, relevant_ids, limit=limit, score_threshold=0.25)
            all_evaluations.append(evaluation_result)

        micro_results = self.evaluate_multiple_queries(all_evaluations, method="micro")
        macro_results = self.evaluate_multiple_queries(all_evaluations, method="macro")

        return {
            "detailed_results": all_evaluations,
            "micro_average": micro_results,
            "macro_average": macro_results
        }
# test_ag_beyin.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_ag_beyin.py`
- **Açıklama:** Tests for bounded network knowledge and its five-per-day schedule.

## Sınıflar (Classes)

### AgBeyinTest

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

**Açık metodlar:**
- `setUp`
- `tearDown`
- `test_scope_keeps_only_small_private_lan_networks`
- `test_xml_parser_keeps_up_hosts_and_open_tcp_ports`
- `test_ip_neighbor_parser_filters_out_of_scope_and_failed_entries`
- `test_probe_learner_explores_untried_methods_then_prefers_yield`
- `test_skill_confidence_uses_only_validated_probe_results`
- `test_peer_prior_only_breaks_ties_after_local_skill_validation`
- `test_consolidation_deduplicates_metadata_without_discarding_knowledge`
- `test_ip_neighbor_reward_only_counts_neighbor_table_observations`
- `test_local_reference_files_teach_known_port_names`
- `test_local_knowledge_learning_is_independent_of_network_scan`
- `test_tool_help_is_learned_and_cached`
- `test_failed_scan_from_old_profile_is_due_once`
- `test_mdns_parser_keeps_only_scoped_resolved_services`
- `test_scans_and_learns_no_more_than_five_per_rolling_day`


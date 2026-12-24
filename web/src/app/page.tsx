import analyticsData from "@/data/analytics.json";
import strategiesData from "@/data/strategies.json";
import { ChemistryArchiveApp } from "@/components/ChemistryArchiveApp";
import type { AnalyticsDataset } from "@/types/analytics";
import type { StrategiesDataset } from "@/types/strategies";

export default function HomePage() {
  return (
    <ChemistryArchiveApp
      data={analyticsData as unknown as AnalyticsDataset}
      strategies={strategiesData as unknown as StrategiesDataset}
    />
  );
}

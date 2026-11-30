import React, { useEffect, useState } from "react";
import ForgeReconciler, { Box, Button, Heading, Inline, Lozenge, Stack, Text } from "@forge/react";
import { invoke } from "@forge/bridge";

const DashboardGadget = () => {
  const [payload, setPayload] = useState(null);

  useEffect(() => {
    invoke("getSprintConfidence", { sprintId: "release-2.14-payments" }).then(setPayload);
  }, []);

  if (!payload) {
    return <Text>Loading sprint release confidence…</Text>;
  }

  const { report, sprintId } = payload;
  const appearance = report.grade === "SHIP" ? "success" : report.grade === "CAUTION" ? "moved" : "removed";

  return (
    <Box padding="space.200">
      <Stack space="space.200">
        <Inline spread="space-between" alignBlock="center">
          <Heading as="h2">ReleasePulse — {sprintId}</Heading>
          <Lozenge appearance={appearance}>
            {report.score}/100 · {report.grade}
          </Lozenge>
        </Inline>
        {report.breakdown.map((pillar) => (
          <Inline key={pillar.key} spread="space-between">
            <Text>{pillar.label}</Text>
            <Text>
              {pillar.score}/{pillar.max_score}
            </Text>
          </Inline>
        ))}
        <Button appearance="primary" onClick={() => invoke("getSprintConfidence", { sprintId })}>
          Refresh MCP Context
        </Button>
      </Stack>
    </Box>
  );
};

ForgeReconciler.render(
  <React.StrictMode>
    <DashboardGadget />
  </React.StrictMode>
);

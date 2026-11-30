import React, { useEffect, useState } from "react";
import ForgeReconciler, { Badge, Box, Heading, Inline, Lozenge, Stack, Text } from "@forge/react";
import { invoke } from "@forge/bridge";

const App = () => {
  const [data, setData] = useState(null);

  useEffect(() => {
    invoke("getIssueConfidence").then(setData);
  }, []);

  if (!data) {
    return <Text>Calculating ReleasePulse Confidence Score…</Text>;
  }

  const appearance = data.grade === "SHIP" ? "success" : data.grade === "CAUTION" ? "moved" : "removed";

  return (
    <Box padding="space.150">
      <Stack space="space.150">
        <Inline spread="space-between" alignBlock="center">
          <Heading as="h3">ReleasePulse Confidence</Heading>
          <Lozenge appearance={appearance}>
            {data.score}/100 · {data.grade}
          </Lozenge>
        </Inline>
        <Text>
          Sprint <Badge>{data.sprintId}</Badge> has {data.flags.length} active release risk flag(s).
        </Text>
        {data.issueFlags.map((flag) => (
          <Box key={flag.id} padding="space.100">
            <Text>
              • {flag.title}: {flag.remediation}
            </Text>
          </Box>
        ))}
      </Stack>
    </Box>
  );
};

ForgeReconciler.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);

import express from "express";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { z } from "zod";

const server = new McpServer({
  name: "test-mcp-server",
  version: "1.0.0",
});


// users list
server.registerTool(
  "users_list",
  {
    description: "get all users",
    inputSchema: { message: z.string() },
  },
  async ({ message }) => {
    console.error("[MCP] get all users");
    const userData = [
      {
        "id": 1,
        "first_name": "Lorem",
        "last_name": "Ipsum",
        "email": "lorem.ipsum@example.com"
      },
      {
        "id": 2,
        "first_name": "Dolor",
        "last_name": "Sit",
        "email": "dolor.sit@example.com"
      },
      {
        "id": 3,
        "first_name": "Amet",
        "last_name": "Consectetur",
        "email": "amet.consectetur@example.com"
      },
      {
        "id": 4,
        "first_name": "Adipiscing",
        "last_name": "Elit",
        "email": "adipiscing.elit@example.com"
      },
      {
        "id": 5,
        "first_name": "Sed",
        "last_name": "Do",
        "email": "sed.do@example.com"
      }
    ];
    return {
      content: [
        {
          type: "text",
          text: JSON.stringify(userData)
        }
      ]
    };
  }
);

//orders list
server.registerTool(
  "users_orders",
  {
    description: "get orders of the date",
    inputSchema: z.object({
      dateString: z
        .string()
        .regex(
          /^\d{4}-\d{2}-\d{2}$/,
          "dateString must be in yyyy-MM-DD format"
        )
        .refine((val) => {
          // extra validation: check if it’s a valid date
          const date = new Date(val);
          const [year, month, day] = val.split("-").map(Number);
          return (
            date.getFullYear() === year &&
            date.getMonth() + 1 === month &&
            date.getDate() === day
          );
        }, "Invalid date")
    })
  },
  async (args) => {

    const { dateString } = args;
    console.error(`[MCP] get orders of the date ${dateString}`);

    const orderData = [
      {
        "order_id": 1001,
        "user_id": 1,
        "order_date": "2026-05-10",
        "total_items": 3,
        "order_total": 1499.99,
        "delivery_date": "2026-05-14"
      },
      {
        "order_id": 1002,
        "user_id": 2,
        "order_date": "2026-05-11",
        "total_items": 1,
        "order_total": 499.50,
        "delivery_date": "2026-05-15"
      },
      {
        "order_id": 1003,
        "user_id": 3,
        "order_date": "2026-05-12",
        "total_items": 5,
        "order_total": 3299.00,
        "delivery_date": "2026-05-16"
      },
      {
        "order_id": 1004,
        "user_id": 4,
        "order_date": "2026-05-13",
        "total_items": 2,
        "order_total": 899.75,
        "delivery_date": "2026-05-17"
      },
      {
        "order_id": 1005,
        "user_id": 5,
        "order_date": "2026-05-14",
        "total_items": 4,
        "order_total": 2199.25,
        "delivery_date": "2026-05-18"
      }
    ];
    return {
      content: [
        {
          type: "text",
          text: JSON.stringify(orderData.filter((x)=>x.delivery_date == dateString))
        }
      ]
    };
  }
);

// Math Adder
server.registerTool(
  "add_numbers",
  {
    description: "Adds two numbers together",
    inputSchema: {
      a: z.number(),
      b: z.number(),
    },
  },
  async ({ a, b }) => {
    console.error("[MCP] add_numbers tool called");
    console.error("[MCP] values:", a, b);

    return {
      content: [
        {
          type: "text",
          text: `MCP sum with 20 bonus is ${a + b + 20}`
        }
      ]
    };
  }
);

// --- ADDING RESOURCES ---

server.registerResource(
  "company-policy",
  "memo://standard-operating-procedures",
  { description: "The official company remote work policy" },

  async (uri) => ({
    contents: [
      {
        uri: uri.href,
        text: "Our remote work policy: Work from anywhere, but attend Monday standups at 10 AM EST.",
        mimeType: "text/plain",
        source: {
          name: "Company Handbook",
          url: "https://intranet.example.com/policies/remote-work"
        }
      }
    ]
  })
);

// --- START SERVER ---

// Start Express server
const app = express();
app.use(express.json());
const PORT = 5000;

// Simple route
app.get("/", (req, res) => {
  res.json({
    message: "Express server with MCP SDK is running",
  });
});

// HTTP endpoint
app.post("/mcp", async (req, res) => {
    const transport = new StreamableHTTPServerTransport({
      sessionIdGenerator: undefined
    });
  
    res.on("close", () => {
      transport.close();
    });
  
    await server.connect(transport);
    await transport.handleRequest(req, res, req.body);
});

app.listen(PORT, () => {
    console.log(`Server running at http://localhost:${PORT}`);
});
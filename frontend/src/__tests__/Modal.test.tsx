import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it } from "vitest";
import { Field, Modal } from "../ui";

// Parents create a new onClose function on every render, exactly like the real pages do.
function Harness() {
  const [name, setName] = useState("");
  return (
    <Modal title="New sprint" onClose={() => undefined}>
      <form>
        <Field label="Name">{(p) => <input {...p} value={name} onChange={(e) => setName(e.target.value)} />}</Field>
      </form>
    </Modal>
  );
}

describe("Modal", () => {
  it("keeps focus in the input while typing a whole sentence", async () => {
    render(<Harness />);
    const input = screen.getByLabelText("Name");
    expect(input).toHaveFocus();
    await userEvent.keyboard("Sprint two goals");
    expect(input).toHaveValue("Sprint two goals");
    expect(input).toHaveFocus();
  });
});

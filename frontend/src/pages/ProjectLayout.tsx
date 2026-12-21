import { NavLink, Outlet, useOutletContext, useParams } from "react-router-dom";
import { get } from "../api";
import type { Project, User } from "../types";
import { Async, Pill, useLoad } from "../ui";

export interface ProjectCtx {
  project: Project;
  projectId: number;
  members: User[];
  reload: () => void;
}
export const useProject = () => useOutletContext<ProjectCtx>();

export default function ProjectLayout() {
  const { projectId } = useParams();
  const id = Number(projectId);
  const state = useLoad(async () => {
    const [project, members] = await Promise.all([get<Project>(`/projects/${id}`), get<User[]>(`/projects/${id}/members`)]);
    return { project, members };
  }, [id]);

  return (
    <Async state={state}>
      {({ project, members }) => (
        <>
          <div className="page-head">
            <div>
              <div className="sub"><NavLink to="/projects">Projects</NavLink> / {project.name}</div>
              <h1>{project.name}</h1>
            </div>
            <Pill value={project.status} />
          </div>
          <nav className="tabs" aria-label="Project sections">
            <NavLink to="" end>Overview</NavLink>
            <NavLink to="requirements">Requirements</NavLink>
            <NavLink to="sprints">Sprints</NavLink>
            <NavLink to="test-cases">Test cases</NavLink>
            <NavLink to="test-runs">Test execution</NavLink>
            <NavLink to="reports">Reports</NavLink>
          </nav>
          <Outlet context={{ project, projectId: id, members, reload: state.reload } satisfies ProjectCtx} />
        </>
      )}
    </Async>
  );
}
